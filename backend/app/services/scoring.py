import re
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from backend.app.models.schema import PortfolioDB, PropertyDB, ExtractedAttributeDB, IssueDB
from backend.app.services.normalizer import is_standard_construction_term, VALID_USPS_STATES

WEIGHTS = {
    "completeness": 0.40,
    "consistency": 0.30,
    "provenance": 0.20,
    "recency": 0.10,
}

SEVERITY_PENALTY = {
    "critical": 15.0,
    "major": 8.0,
    "minor": 2.0,
}

class QualityScoringEngine:
    """
    Phase 2 Transparent 4-Factor Data Quality Scoring Engine:
      Q = 0.40 * C_comp + 0.30 * C_cons + 0.20 * C_prov + 0.10 * C_rec

    Computes both per-property quality scores and portfolio-wide aggregate metrics,
    plus a projected post-resolution score showing immediate uplift when open issues are resolved.
    """

    def __init__(self, db: Session):
        self.db = db

    def score_portfolio(self, portfolio_id: str) -> Dict[str, Any]:
        portfolio = self.db.query(PortfolioDB).filter(PortfolioDB.id == portfolio_id).first()
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        properties = self.db.query(PropertyDB).filter(PropertyDB.portfolio_id == portfolio_id).all()
        if not properties:
            portfolio.overall_quality_score = 0.0
            portfolio.completeness_score = 0.0
            portfolio.consistency_score = 0.0
            portfolio.provenance_score = 0.0
            portfolio.recency_score = 0.0
            portfolio.total_insured_value = 0.0
            portfolio.open_issues_count = 0
            self.db.commit()
            return self._empty_breakdown(portfolio_id)

        issues = self.db.query(IssueDB).filter(IssueDB.portfolio_id == portfolio_id).all()
        open_issues = [i for i in issues if i.status in ("open", "in_review")]

        all_attrs = (
            self.db.query(ExtractedAttributeDB)
            .filter(ExtractedAttributeDB.property_id.in_([p.id for p in properties]))
            .all()
        )
        attrs_by_prop: Dict[str, List[ExtractedAttributeDB]] = {p.id: [] for p in properties}
        for a in all_attrs:
            if a.property_id in attrs_by_prop:
                attrs_by_prop[a.property_id].append(a)

        issues_by_prop: Dict[str, List[IssueDB]] = {p.id: [] for p in properties}
        for i in open_issues:
            if i.property_id in issues_by_prop:
                issues_by_prop[i.property_id].append(i)

        prop_comp_scores: List[float] = []
        prop_prov_scores: List[float] = []
        prop_rec_scores: List[float] = []
        total_penalty_points = 0.0

        severity_counts = {"critical": 0, "major": 0, "minor": 0}
        category_counts: Dict[str, int] = {}

        for iss in open_issues:
            sev = iss.severity.lower()
            if sev in severity_counts:
                severity_counts[sev] += 1
            category_counts[iss.category] = category_counts.get(iss.category, 0) + 1
            total_penalty_points += SEVERITY_PENALTY.get(sev, 2.0)

        for prop in properties:
            prop_issues = issues_by_prop.get(prop.id, [])
            prop_attrs = attrs_by_prop.get(prop.id, [])

            c_comp = self._compute_property_completeness(prop, prop_issues)
            c_prov = self._compute_property_provenance(prop, prop_attrs, prop_issues)
            c_rec = self._compute_property_recency(prop)

            prop_penalty = sum(SEVERITY_PENALTY.get(i.severity.lower(), 2.0) for i in prop_issues)
            c_cons = max(0.0, 100.0 - prop_penalty)

            prop_q = (
                WEIGHTS["completeness"] * c_comp
                + WEIGHTS["consistency"] * c_cons
                + WEIGHTS["provenance"] * c_prov
                + WEIGHTS["recency"] * c_rec
            )
            prop.data_quality_score = round(prop_q, 1)
            prop.validation_status = "flagged_exceptions" if prop_issues else "validated"

            prop_comp_scores.append(c_comp)
            prop_prov_scores.append(c_prov)
            prop_rec_scores.append(c_rec)

        avg_comp = sum(prop_comp_scores) / len(prop_comp_scores)
        avg_prov = sum(prop_prov_scores) / len(prop_prov_scores)
        avg_rec = sum(prop_rec_scores) / len(prop_rec_scores)

        # Portfolio consistency deducts severity penalties across active unresolved exceptions
        # Scaled relative to portfolio size so unresolved defects visibly depress consistency
        norm_penalty = (total_penalty_points / max(1, len(properties))) * 22.5
        portfolio_cons = max(0.0, min(100.0, 100.0 - norm_penalty))

        overall_q = (
            WEIGHTS["completeness"] * avg_comp
            + WEIGHTS["consistency"] * portfolio_cons
            + WEIGHTS["provenance"] * avg_prov
            + WEIGHTS["recency"] * avg_rec
        )

        # Projected post-resolution uplift score (when open issues are resolved)
        projected_comp = min(100.0, avg_comp + (100.0 - avg_comp) * 0.78)
        projected_prov = min(100.0, avg_prov + (100.0 - avg_prov) * 0.85)
        projected_q = (
            WEIGHTS["completeness"] * projected_comp
            + WEIGHTS["consistency"] * 100.0
            + WEIGHTS["provenance"] * projected_prov
            + WEIGHTS["recency"] * avg_rec
        )

        total_tiv = sum(p.total_insured_value or 0.0 for p in properties)
        flagged_count = sum(1 for p in properties if p.validation_status == "flagged_exceptions")

        portfolio.total_insured_value = round(total_tiv, 2)
        portfolio.completeness_score = round(avg_comp, 1)
        portfolio.consistency_score = round(portfolio_cons, 1)
        portfolio.provenance_score = round(avg_prov, 1)
        portfolio.recency_score = round(avg_rec, 1)
        portfolio.overall_quality_score = round(overall_q, 1)
        portfolio.open_issues_count = len(open_issues)

        self.db.commit()

        return {
            "portfolio_id": portfolio_id,
            "overall_quality_score": portfolio.overall_quality_score,
            "completeness_score": portfolio.completeness_score,
            "consistency_score": portfolio.consistency_score,
            "provenance_score": portfolio.provenance_score,
            "recency_score": portfolio.recency_score,
            "projected_post_resolution_score": round(projected_q, 1),
            "total_properties": len(properties),
            "validated_properties": len(properties) - flagged_count,
            "flagged_properties": flagged_count,
            "open_issues_total": len(open_issues),
            "severity_breakdown": severity_counts,
            "category_breakdown": category_counts,
            "weights": WEIGHTS,
        }

    def _compute_property_completeness(self, prop: PropertyDB, open_issues: List[IssueDB]) -> float:
        """
        Weighted field completeness across core & secondary CAT modeling attributes:
        - Location & TIV: weight 3.0 each
        - Construction & Occupancy: weight 2.5 each
        - Protection & Building Geometry: weight 1.5 each
        - Secondary Protection Details (sprinkler_type, effective_date): weight 1.0 each
        Fields flagged with unresolved invalid_format / arithmetic_mismatch / unclassified_vocabulary
        receive partial credit until validated.
        """
        flagged_attrs = {i.affected_attribute: i.category for i in open_issues}

        checks = [
            ("address_line1", bool(prop.address_line1) and "p.o. box" not in prop.address_line1.lower(), 3.0),
            ("city", bool(prop.city), 2.0),
            ("state_province", (prop.state_province or "").upper() in VALID_USPS_STATES, 2.0),
            ("postal_code", bool(re.match(r'^\d{5}(-\d{4})?$', str(prop.postal_code or ""))), 3.0),
            ("total_insured_value", (prop.total_insured_value or 0.0) > 0, 3.0),
            ("construction_class", bool(prop.construction_code_iso), 2.5),
            ("occupancy_code", bool(prop.occupancy_description), 2.5),
            ("sprinkler_system", prop.sprinkler_system is not None, 1.5),
            ("year_built", prop.year_built is not None, 1.5),
            ("square_footage", prop.square_footage is not None, 1.5),
            ("number_of_stories", prop.number_of_stories is not None, 1.5),
            ("sprinkler_type", bool(prop.sprinkler_type) or (prop.sprinkler_system is False), 1.0),
            ("effective_date", bool(prop.effective_date), 1.0),
        ]

        total_weight = sum(w for _, _, w in checks)
        earned_weight = 0.0
        for attr, present, w in checks:
            if present:
                # Apply penalty if attribute has an active unresolved conflict or invalid raw entry
                if attr in flagged_attrs:
                    earned_weight += w * 0.5
                else:
                    earned_weight += w

        return (earned_weight / total_weight) * 100.0 if total_weight > 0 else 0.0

    def _compute_property_provenance(
        self, prop: PropertyDB, attrs: List[ExtractedAttributeDB], open_issues: List[IssueDB]
    ) -> float:
        """
        Measures ratio of canonical attributes backed by verifiable document snippet/coords
        and without unresolved cross-document authority conflicts.
        """
        canonical_attrs = [a for a in attrs if a.is_canonical]
        if not canonical_attrs:
            return 0.0
        verified = sum(
            1 for a in canonical_attrs
            if a.document_id and (a.page_number is not None or a.row_index is not None or a.sheet_name is not None)
        )
        base_ratio = (verified / len(canonical_attrs)) * 100.0
        # Active unresolved conflicts reduce provenance trust by 12 pts per unresolved issue
        conflict_penalty = sum(12.0 for i in open_issues if i.category in ("cross_document_conflict", "suspected_duplicate", "invalid_format"))
        return max(0.0, min(100.0, base_ratio - conflict_penalty))

    def _compute_property_recency(self, prop: PropertyDB) -> float:
        """
        Measures freshness of policy effective date and physical survey coverage.
        """
        score = 80.0
        if prop.effective_date and ("2026" in prop.effective_date or "2025" in prop.effective_date):
            score += 15.0
        if prop.last_survey_date:
            score += 5.0
        return min(100.0, score)

    def _empty_breakdown(self, portfolio_id: str) -> Dict[str, Any]:
        return {
            "portfolio_id": portfolio_id,
            "overall_quality_score": 0.0,
            "completeness_score": 0.0,
            "consistency_score": 0.0,
            "provenance_score": 0.0,
            "recency_score": 0.0,
            "projected_post_resolution_score": 0.0,
            "total_properties": 0,
            "validated_properties": 0,
            "flagged_properties": 0,
            "open_issues_total": 0,
            "severity_breakdown": {"critical": 0, "major": 0, "minor": 0},
            "category_breakdown": {},
            "weights": WEIGHTS,
        }
