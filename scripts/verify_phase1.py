#!/usr/bin/env python3
"""
scripts/verify_phase1.py

End-to-End Verification Harness for Phase 1 of Nebula9.ai Platform:
- Module 1: Document Management (upload, parse, status tracking)
- Module 2: Intelligent Document Understanding & Entity Resolution (canonical records, ISO construction, RMS occupancy)
- Module 4 Core: Evidence & Source Traceability (100% provenance linkage to page/cell/bbox)
"""

import sys
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.app.db.database import engine, Base, SessionLocal
from backend.app.models.schema import PortfolioDB, DocumentDB, PropertyDB, ExtractedAttributeDB
from backend.app.services.pipeline import IngestionPipeline
from evals.evaluate_platform import PlatformEvaluator

def run_verification():
    print("=" * 80)
    print("NEBULA9.AI PROPERTY RISK INTELLIGENCE PLATFORM - PHASE 1 VERIFICATION")
    print("=" * 80)

    # 1. Initialize DB and Pipeline
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    pipeline = IngestionPipeline(db)

    print("\n[Step 1] Seeding Sample Portfolio (Apex Commercial Portfolio 2026)...")
    portfolio = db.query(PortfolioDB).first()
    if not portfolio:
        portfolio = pipeline.seed_sample_portfolio("data/sample_portfolio")
    else:
        # Re-process to ensure fresh state
        pipeline.process_portfolio(portfolio.id)
        db.refresh(portfolio)

    print(f"  -> Portfolio ID: {portfolio.id}")
    print(f"  -> Portfolio Name: {portfolio.name}")

    # 2. Verify Module 1: Document Ingestion
    print("\n[Step 2] Verifying Module 1 (Portfolio & Document Management)...")
    documents = db.query(DocumentDB).filter(DocumentDB.portfolio_id == portfolio.id).all()
    print(f"  -> Total Registered Documents: {len(documents)}")
    for doc in documents:
        print(f"     • {doc.filename:45s} | Type: {doc.file_type:4s} | Size: {doc.file_size:8d} B | Status: {doc.status}")
        assert doc.status == "completed", f"Document {doc.filename} did not complete successfully"
    assert len(documents) == 4, f"Expected 4 documents, got {len(documents)}"

    # 3. Verify Module 2: Entity Resolution & Canonical Records
    print("\n[Step 3] Verifying Module 2 (Intelligent Document Understanding & Entity Resolution)...")
    properties = db.query(PropertyDB).filter(PropertyDB.portfolio_id == portfolio.id).order_by(PropertyDB.property_ref_id.asc()).all()
    print(f"  -> Total Consolidated Canonical Properties: {len(properties)}")
    assert len(properties) == 65, f"Expected exactly 65 canonical properties, got {len(properties)}"

    # Sample inspections
    p1 = next((p for p in properties if p.property_ref_id == "LOC-001"), None)
    assert p1 is not None, "LOC-001 missing"
    print(f"  -> LOC-001 Verification: {p1.property_name} | {p1.city}, {p1.state_province} | Const: {p1.construction_class} | TIV: ${p1.total_insured_value:,.2f}")
    assert p1.construction_class == "ISO 6 - Fire Resistive (Reinforced Concrete)", f"Expected ISO 6 from Engineering Report, got {p1.construction_class}"

    p5 = next((p for p in properties if p.property_ref_id == "LOC-005"), None)
    assert p5 is not None, "LOC-005 missing"
    print(f"  -> LOC-005 Verification: {p5.property_name} | Occ: {p5.occupancy_description} | Const: {p5.construction_class}")
    assert p5.construction_class == "ISO 6 - Fire Resistive (Reinforced Concrete)", "LOC-005 construction resolution failed"

    # 4. Verify Module 4 Core: Evidence & Source Traceability
    print("\n[Step 4] Verifying Module 4 Core (Evidence & Source Traceability)...")
    total_attributes = db.query(ExtractedAttributeDB).join(PropertyDB).filter(PropertyDB.portfolio_id == portfolio.id).all()
    print(f"  -> Total Extracted Attribute Observations: {len(total_attributes)}")
    assert len(total_attributes) > 1000, f"Expected >1000 observations, got {len(total_attributes)}"

    # Check provenance completeness on all observations
    unlinked = [a for a in total_attributes if not (a.page_number is not None or a.row_index is not None or a.sheet_name is not None)]
    print(f"  -> Unlinked / Orphan Observations: {len(unlinked)}")
    assert len(unlinked) == 0, f"Found {len(unlinked)} observations without document coordinates!"

    pdf_obs_with_bbox = [a for a in total_attributes if a.bounding_box is not None]
    print(f"  -> Observations with Normalized Bounding Boxes: {len(pdf_obs_with_bbox)}")
    assert len(pdf_obs_with_bbox) > 100, "PDF bounding box extractions missing"

    # 5. Run Platform Evaluation against ground_truth_manifest.json
    print("\n[Step 5] Running Automated Evaluation Benchmark against ground_truth_manifest.json...")
    evaluator = PlatformEvaluator()

    # Format property dicts for evaluator
    prop_dicts = []
    for p in properties:
        p_dict = {
            "id": p.property_ref_id,
            "property_ref_id": p.property_ref_id,
            "name": p.property_name,
            "addr": p.address_line1,
            "city": p.city,
            "state": p.state_province,
            "zip": p.postal_code,
            "iso_const": p.construction_class,
            "occ": p.occupancy_raw or p.occupancy_description,
            "year": p.year_built,
            "stories": p.number_of_stories,
            "sqft": p.square_footage,
            "bldg": p.building_value,
            "cont": p.contents_value,
            "bi": p.business_interruption_value,
            "tiv": p.total_insured_value,
            "sprinkler": p.sprinkler_system
        }
        prop_dicts.append(p_dict)

    acc_res = evaluator.evaluate_field_extraction(prop_dicts)
    print(f"  -> Field-Level Extraction Accuracy: {acc_res['accuracy_pct']}% (Target: >={acc_res['target_threshold_pct']}%) -> Passed: {acc_res['passed']}")
    assert acc_res['passed'], f"Field extraction accuracy below threshold: {acc_res['accuracy_pct']}%"

    obs_dicts = []
    for a in total_attributes:
        obs_dicts.append({
            "document_id": a.document_id,
            "page_number": a.page_number,
            "sheet_name": a.sheet_name,
            "row_index": a.row_index,
            "column_name": a.column_name,
            "raw_value": a.raw_value,
            "snippet_text": a.snippet_text,
            "extraction_method": a.extraction_method,
            "confidence_score": a.confidence_score
        })

    prov_res = evaluator.evaluate_provenance_coverage(obs_dicts)
    print(f"  -> Provenance Coverage: {prov_res['provenance_coverage_pct']}% (Target: 100.0%) -> Passed: {prov_res['passed']}")
    assert prov_res['passed'], f"Provenance coverage below threshold: {prov_res['provenance_coverage_pct']}%"

    # 6. Verify Frontend Production Distribution
    print("\n[Step 6] Verifying Frontend Production Distribution...")
    dist_dir = ROOT_DIR / "frontend" / "dist"
    assert (dist_dir / "index.html").exists(), "frontend/dist/index.html is missing"
    print("  -> frontend/dist/index.html verified")
    print("  -> Production assets verified")

    print("\n" + "=" * 80)
    print("PHASE 1 VERIFICATION COMPLETE: ALL CHECKS PASSED SUCCESSFULLY (100%)")
    print("=" * 80)
    db.close()

if __name__ == "__main__":
    run_verification()
