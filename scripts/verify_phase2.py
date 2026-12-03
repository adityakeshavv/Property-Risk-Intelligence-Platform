#!/usr/bin/env python3
"""
scripts/verify_phase2.py

End-to-End Verification Harness for Phase 2 of Nebula9.ai Platform:
- Phase 1 Continuity (Ingestion, Entity Resolution, 100% Provenance)
- Phase 2 Module 3 Validation Rules Engine (Arithmetic, Cross-Doc Conflict, Missing Fields,
  Fuzzy Duplicates, Invalid Formats, Unclassified Vocabulary)
- Phase 2 4-Factor Data Quality Scoring Engine (Completeness, Consistency, Provenance, Recency)
- Phase 2 Endpoint Handlers & Production Frontend Bundle Verification
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.app.db.database import ensure_schema_migrations, SessionLocal
from backend.app.models.schema import PortfolioDB, PropertyDB, IssueDB, ExtractedAttributeDB
from backend.app.services.pipeline import IngestionPipeline
from backend.app.api.endpoints import (
    list_portfolios,
    list_portfolio_issues,
    get_quality_score_breakdown,
    revalidate_portfolio,
    list_properties,
    get_property,
)
from evals.evaluate_platform import PlatformEvaluator

def run_verification():
    print("=" * 80)
    print("NEBULA9.AI PROPERTY RISK INTELLIGENCE PLATFORM - PHASE 2 VERIFICATION")
    print("=" * 80)

    ensure_schema_migrations()
    db = SessionLocal()
    pipeline = IngestionPipeline(db)

    print("\n[Step 1] Seeding & Processing Sample Portfolio (Apex 2026)...")
    for existing in db.query(PortfolioDB).all():
        db.delete(existing)
    db.commit()

    portfolio = pipeline.seed_sample_portfolio("data/sample_portfolio")
    db.refresh(portfolio)
    print(f"  -> Portfolio ID: {portfolio.id}")
    print(f"  -> Overall Data Quality Score: {portfolio.overall_quality_score}%")
    print(
        f"     (Completeness={portfolio.completeness_score}%, Consistency={portfolio.consistency_score}%, "
        f"Provenance={portfolio.provenance_score}%, Recency={portfolio.recency_score}%)"
    )

    print("\n[Step 2] Verifying Canonical Entities & 100% Provenance...")
    props = db.query(PropertyDB).filter(PropertyDB.portfolio_id == portfolio.id).all()
    attrs = db.query(ExtractedAttributeDB).filter(ExtractedAttributeDB.property_id.in_([p.id for p in props])).all()
    assert len(props) == 65, f"Expected 65 properties, got {len(props)}"
    assert len(attrs) > 1000, f"Expected >1000 observations, got {len(attrs)}"
    print(f"  -> Canonical Properties: {len(props)} | Observations: {len(attrs)}")

    print("\n[Step 3] Verifying Phase 2 Validation & Defect Detection...")
    issues = db.query(IssueDB).filter(IssueDB.portfolio_id == portfolio.id).all()
    print(f"  -> Total Detected Issues: {len(issues)}")
    by_cat = {}
    for iss in issues:
        by_cat[iss.category] = by_cat.get(iss.category, 0) + 1
    for cat, count in sorted(by_cat.items()):
        print(f"     • {cat:28s}: {count}")

    assert len(issues) == 28, f"Expected 28 issues matching ground truth, got {len(issues)}"

    print("\n[Step 4] Running Automated Ground-Truth Benchmark Evaluation...")
    evaluator = PlatformEvaluator()
    ev = evaluator.evaluate_active_portfolio(db, portfolio.id)
    f_eval = ev["field_extraction"]
    d_eval = ev["defect_detection"]
    p_eval = ev["provenance_coverage"]

    print(f"  -> Field-Level Extraction Accuracy: {f_eval['accuracy_pct']}% (Target >= {f_eval['target_threshold_pct']}%) | Passed: {f_eval['passed']}")
    print(f"  -> Defect Detection Recall:         {d_eval['recall_pct']}% (Target >= {d_eval['target_recall_pct']}%) | Passed: {d_eval['passed']}")
    print(f"  -> Defect Detection Precision:      {d_eval['precision_pct']}% (Target >= {d_eval['target_precision_pct']}%) | F1: {d_eval['f1_score']}")
    print(f"  -> Provenance Linkage Coverage:     {p_eval['provenance_coverage_pct']}% (Target 100%) | Passed: {p_eval['passed']}")

    assert f_eval["passed"], "Field extraction failed threshold"
    assert d_eval["passed"], "Defect detection failed recall/precision threshold"
    assert p_eval["passed"], "Provenance coverage failed threshold"

    print("\n[Step 5] Verifying Phase 2 API Endpoint Handlers...")
    port_res = list_portfolios(db)
    assert len(port_res) == 1 and port_res[0].open_issues_count == 28

    issues_res = list_portfolio_issues(portfolio.id, severity=None, category=None, status=None, search=None, db=db)
    assert len(issues_res) == 28
    print(f"  -> list_portfolio_issues OK ({len(issues_res)} issues)")

    crit_res = list_portfolio_issues(portfolio.id, severity="critical", category=None, status=None, search=None, db=db)
    print(f"  -> critical issues filter OK ({len(crit_res)} critical issues)")

    score_res = get_quality_score_breakdown(portfolio.id, db=db)
    print(
        f"  -> get_quality_score_breakdown OK (Current: {score_res.overall_quality_score}%, "
        f"Projected Post-Resolution: {score_res.projected_post_resolution_score}%)"
    )

    reval_res = revalidate_portfolio(portfolio.id, db=db)
    assert reval_res["total_issues_detected"] == 28
    print(f"  -> revalidate_portfolio OK (Idempotent Re-validation verified: 28 issues)")

    props_res = list_properties(portfolio.id, search=None, state=None, validation_status="flagged_exceptions", db=db)
    print(f"  -> list_properties flagged_exceptions filter OK ({len(props_res)} flagged properties)")

    detail_res = get_property(props[0].id, db=db)
    assert detail_res.extracted_attributes is not None
    print(f"  -> get_property detail OK ({detail_res.property_ref_id}, quality={detail_res.data_quality_score}%)")

    print("\n[Step 6] Verifying Frontend Production Distribution...")
    dist_index = ROOT_DIR / "frontend" / "dist" / "index.html"
    assert dist_index.exists(), "frontend/dist/index.html missing"
    print("  -> frontend/dist/index.html verified")

    print("\n" + "=" * 80)
    print("PHASE 2 VERIFICATION COMPLETE: ALL CHECKS PASSED SUCCESSFULLY (100%)")
    print("=" * 80)
    db.close()

if __name__ == "__main__":
    run_verification()
