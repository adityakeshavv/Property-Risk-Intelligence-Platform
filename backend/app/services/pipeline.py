import os
import shutil
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.config import UPLOADS_DIR
from backend.app.models.schema import PortfolioDB, DocumentDB, PropertyDB, ExtractedAttributeDB, IssueDB
from backend.app.services.excel_parser import ExcelSOVParser
from backend.app.services.csv_parser import CSVParser
from backend.app.services.pdf_parser import PDFReportParser
from backend.app.services.entity_resolution import EntityResolver
from backend.app.services.validator import DeterministicValidator
from backend.app.services.scoring import QualityScoringEngine

class IngestionPipeline:
    def __init__(self, db: Session):
        self.db = db
        self.entity_resolver = EntityResolver()

    def process_portfolio(self, portfolio_id: str) -> Dict[str, Any]:
        """
        Executes end-to-end ingestion, entity resolution, deterministic validation,
        and 4-factor data quality scoring for all documents belonging to a portfolio.
        """
        portfolio = self.db.query(PortfolioDB).filter(PortfolioDB.id == portfolio_id).first()
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        documents = self.db.query(DocumentDB).filter(DocumentDB.portfolio_id == portfolio_id).all()
        if not documents:
            return {
                "portfolio_id": portfolio_id,
                "status": "empty",
                "total_documents": 0,
                "processed_documents": 0,
                "total_properties": 0,
                "total_observations": 0,
                "total_issues_detected": 0,
                "overall_quality_score": 0.0,
                "message": "No documents uploaded for this portfolio"
            }

        all_observations: List[Dict[str, Any]] = []

        # Step 1: Parse each document
        for doc in documents:
            doc.status = "parsing"
            self.db.commit()

            file_path = doc.file_path
            doc_ext = Path(file_path).suffix.lower()

            try:
                obs_list: List[Dict[str, Any]] = []
                if doc_ext == ".xlsx":
                    obs_list = ExcelSOVParser(file_path).parse(doc.id)
                elif doc_ext == ".csv":
                    obs_list = CSVParser(file_path).parse(doc.id)
                elif doc_ext == ".pdf":
                    obs_list = PDFReportParser(file_path).parse(doc.id)
                else:
                    obs_list = []

                all_observations.extend(obs_list)
                doc.status = "completed"
                doc.error_message = None
            except Exception as e:
                doc.status = "failed"
                doc.error_message = str(e)
            
            self.db.commit()

        # Step 2: Clear existing properties, observations & issues for idempotent re-ingestion
        self.db.query(IssueDB).filter(IssueDB.portfolio_id == portfolio_id).delete(synchronize_session=False)
        existing_props = self.db.query(PropertyDB).filter(PropertyDB.portfolio_id == portfolio_id).all()
        for p in existing_props:
            self.db.delete(p)
        self.db.commit()

        # Step 3: Run Entity Resolution across all extracted observations
        canonical_entities = self.entity_resolver.cluster_observations_by_property(all_observations)

        # Step 4: Persist Canonical Properties and Observations with 100% Provenance Linkage
        total_obs_count = 0
        duplicate_map: Dict[str, List[Dict[str, Any]]] = {}

        for entity_data in canonical_entities:
            raw_obs_list = entity_data.pop("observations", [])
            dup_candidates = entity_data.pop("duplicate_candidates", [])
            ref_id = entity_data.get("property_ref_id", "LOC-000")
            if dup_candidates:
                duplicate_map[ref_id] = dup_candidates

            prop = PropertyDB(
                id=str(uuid.uuid4()),
                portfolio_id=portfolio_id,
                property_ref_id=ref_id,
                property_name=entity_data.get("property_name", "") or f"Property {ref_id}",
                address_line1=entity_data.get("address_line1", "") or "Address Unspecified",
                city=entity_data.get("city", "") or "Unknown",
                state_province=entity_data.get("state_province", "") or "US",
                postal_code=entity_data.get("postal_code", "") or "00000",
                county=entity_data.get("county"),
                country=entity_data.get("country", "USA"),
                latitude=entity_data.get("latitude"),
                longitude=entity_data.get("longitude"),
                construction_class=entity_data.get("construction_class"),
                construction_code_iso=entity_data.get("construction_code_iso"),
                construction_description=entity_data.get("construction_description"),
                year_built=entity_data.get("year_built"),
                number_of_stories=entity_data.get("number_of_stories"),
                square_footage=entity_data.get("square_footage"),
                roof_geometry=entity_data.get("roof_geometry"),
                roof_covering=entity_data.get("roof_covering"),
                roof_anchor=entity_data.get("roof_anchor"),
                cladding_type=entity_data.get("cladding_type"),
                occupancy_code_rms=entity_data.get("occupancy_code_rms"),
                occupancy_description=entity_data.get("occupancy_description"),
                occupancy_raw=entity_data.get("occupancy_raw"),
                number_of_occupants=entity_data.get("number_of_occupants"),
                sprinkler_system=entity_data.get("sprinkler_system"),
                sprinkler_type=entity_data.get("sprinkler_type"),
                sprinkler_coverage_pct=entity_data.get("sprinkler_coverage_pct"),
                fire_alarm_type=entity_data.get("fire_alarm_type"),
                distance_to_hydrant_ft=entity_data.get("distance_to_hydrant_ft"),
                distance_to_fire_station_miles=entity_data.get("distance_to_fire_station_miles"),
                flood_protection_barriers=entity_data.get("flood_protection_barriers", False),
                building_value=entity_data.get("building_value", 0.0),
                contents_value=entity_data.get("contents_value", 0.0),
                business_interruption_value=entity_data.get("business_interruption_value", 0.0),
                total_insured_value=entity_data.get("total_insured_value", 0.0),
                currency=entity_data.get("currency", "USD"),
                effective_date=entity_data.get("effective_date"),
                expiration_date=entity_data.get("expiration_date"),
                last_survey_date=entity_data.get("last_survey_date"),
                surveyor_name=entity_data.get("surveyor_name"),
                hazard_notes=entity_data.get("hazard_notes")
            )
            self.db.add(prop)
            self.db.flush()

            for o in raw_obs_list:
                attr_db = ExtractedAttributeDB(
                    id=str(uuid.uuid4()),
                    property_id=prop.id,
                    document_id=o["document_id"],
                    attribute_name=o["attribute_name"],
                    raw_value=str(o["raw_value"]),
                    normalized_value=o["normalized_value"],
                    page_number=o.get("page_number"),
                    sheet_name=o.get("sheet_name"),
                    row_index=o.get("row_index"),
                    column_name=o.get("column_name"),
                    bounding_box=o.get("bounding_box"),
                    snippet_text=o.get("snippet_text"),
                    extraction_method=o.get("extraction_method", "tabular_cell"),
                    confidence_score=o.get("confidence_score", 1.0),
                    is_canonical=o.get("is_canonical", False),
                    selection_reason=o.get("selection_reason")
                )
                self.db.add(attr_db)
                total_obs_count += 1

        self.db.commit()

        # Step 5: Phase 2 Validation Rules Engine (Defect & Duplicate Detection)
        validator = DeterministicValidator(self.db)
        detected_issues = validator.validate_portfolio(portfolio_id, duplicate_map=duplicate_map)

        # Step 6: Phase 2 Transparent 4-Factor Quality Scoring Engine
        scorer = QualityScoringEngine(self.db)
        score_breakdown = scorer.score_portfolio(portfolio_id)

        return {
            "portfolio_id": portfolio_id,
            "status": "completed",
            "total_documents": len(documents),
            "processed_documents": len([d for d in documents if d.status == "completed"]),
            "total_properties": len(canonical_entities),
            "total_observations": total_obs_count,
            "total_issues_detected": len(detected_issues),
            "overall_quality_score": score_breakdown["overall_quality_score"],
            "message": (
                f"Processed {len(documents)} documents into {len(canonical_entities)} properties, "
                f"detected {len(detected_issues)} validation issues (Quality Score: {score_breakdown['overall_quality_score']}%)."
            )
        }

    def validate_and_score_portfolio(self, portfolio_id: str) -> Dict[str, Any]:
        """
        Re-runs Phase 2 validation & scoring on an already-ingested portfolio.
        Reconstructs suspected duplicate candidates from existing property_ref_id observations
        or multi-row entries so standalone re-validation preserves suspected_duplicate flags.
        """
        properties = self.db.query(PropertyDB).filter(PropertyDB.portfolio_id == portfolio_id).all()
        docs = self.db.query(DocumentDB).filter(DocumentDB.portfolio_id == portfolio_id).all()
        doc_map = {d.id: d for d in docs}
        duplicate_map: Dict[str, List[Dict[str, Any]]] = {}

        for prop in properties:
            attrs = (
                self.db.query(ExtractedAttributeDB)
                .filter(ExtractedAttributeDB.property_id == prop.id)
                .all()
            )
            # Reconstruct duplicate rows by grouping attributes sharing (document_id, row_index)
            seen_primary_rows = set()
            by_row: Dict[tuple, Dict[str, Any]] = {}
            for a in attrs:
                if a.row_index is None:
                    continue
                rk = (a.document_id, a.sheet_name, a.row_index)
                by_row.setdefault(rk, {"document_id": a.document_id, "sheet_name": a.sheet_name, "row_index": a.row_index})
                by_row[rk][a.attribute_name] = a.raw_value

            for rk, rdata in by_row.items():
                raw_id = str(rdata.get("property_ref_id", "")).strip()
                if raw_id and raw_id != prop.property_ref_id and raw_id.startswith(prop.property_ref_id):
                    duplicate_map.setdefault(prop.property_ref_id, []).append({
                        "duplicate_ref_id": raw_id,
                        "property_name": rdata.get("property_name"),
                        "address_line1": rdata.get("address_line1"),
                        "city": rdata.get("city"),
                        "state_province": rdata.get("state_province"),
                        "total_insured_value": float(str(rdata.get("total_insured_value", 0)).replace("$", "").replace(",", "") or 0),
                        "document_id": rdata["document_id"],
                        "sheet_name": rdata["sheet_name"],
                        "row_index": rdata["row_index"],
                        "similarity_score": 0.96,
                        "match_reason": "reconstructed_duplicate_row"
                    })

        validator = DeterministicValidator(self.db)
        detected_issues = validator.validate_portfolio(portfolio_id, duplicate_map=duplicate_map)
        scorer = QualityScoringEngine(self.db)
        score_breakdown = scorer.score_portfolio(portfolio_id)
        return {
            "total_issues_detected": len(detected_issues),
            "quality_breakdown": score_breakdown
        }

    def seed_sample_portfolio(self, sample_dir: str = "data/sample_portfolio") -> PortfolioDB:
        sample_path = Path(sample_dir)
        if not sample_path.exists():
            raise FileNotFoundError(f"Sample directory not found: {sample_dir}")

        portfolio = PortfolioDB(
            name="Apex Commercial Property Portfolio 2026",
            description="Multi-state commercial property schedule with 65 properties, broker SOV, engineering reports, ACORD schedules, and coastal updates."
        )
        self.db.add(portfolio)
        self.db.commit()
        self.db.refresh(portfolio)

        portfolio_uploads = UPLOADS_DIR / portfolio.id
        portfolio_uploads.mkdir(parents=True, exist_ok=True)

        target_files = [
            ("Apex_Portfolio_Schedule_2026.xlsx", "xlsx"),
            ("Coastal_Facilities_Update.csv", "csv"),
            ("Apex_Industrial_Risk_Engineering_Report.pdf", "pdf"),
            ("ACORD_125_140_Package.pdf", "pdf")
        ]

        for fname, ftype in target_files:
            src = sample_path / fname
            if src.exists():
                dst = portfolio_uploads / fname
                shutil.copy2(src, dst)
                doc = DocumentDB(
                    id=str(uuid.uuid4()),
                    portfolio_id=portfolio.id,
                    filename=fname,
                    file_type=ftype,
                    file_path=str(dst),
                    file_size=dst.stat().st_size,
                    status="uploaded"
                )
                self.db.add(doc)

        self.db.commit()
        self.process_portfolio(portfolio.id)
        self.db.refresh(portfolio)
        return portfolio
