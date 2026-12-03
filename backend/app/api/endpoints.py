import os
import shutil
import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from backend.app.db.database import get_db
from backend.app.config import UPLOADS_DIR
from backend.app.models.schema import PortfolioDB, DocumentDB, PropertyDB, ExtractedAttributeDB, IssueDB
from backend.app.models.pydantic_models import (
    PortfolioCreate, PortfolioResponse, DocumentResponse,
    PropertyResponse, ExtractedAttributeResponse, IssueResponse,
    QualityScoreBreakdownResponse, IngestionStatusResponse
)
from backend.app.services.pipeline import IngestionPipeline
from backend.app.services.scoring import QualityScoringEngine
from evals.evaluate_platform import PlatformEvaluator

router = APIRouter()

def _build_portfolio_response(p: PortfolioDB, db: Session) -> PortfolioResponse:
    doc_count = db.query(DocumentDB).filter(DocumentDB.portfolio_id == p.id).count()
    prop_count = db.query(PropertyDB).filter(PropertyDB.portfolio_id == p.id).count()
    return PortfolioResponse(
        id=p.id,
        name=p.name,
        description=p.description,
        created_at=p.created_at,
        updated_at=p.updated_at,
        document_count=doc_count,
        property_count=prop_count,
        total_insured_value=p.total_insured_value or 0.0,
        completeness_score=p.completeness_score or 0.0,
        consistency_score=p.consistency_score or 0.0,
        provenance_score=p.provenance_score or 0.0,
        recency_score=p.recency_score or 0.0,
        overall_quality_score=p.overall_quality_score or 0.0,
        open_issues_count=p.open_issues_count or 0,
    )

def _build_issue_response(iss: IssueDB, prop_map: dict) -> IssueResponse:
    prop = prop_map.get(iss.property_id)
    return IssueResponse(
        id=iss.id,
        portfolio_id=iss.portfolio_id,
        property_id=iss.property_id,
        property_ref_id=prop.property_ref_id if prop else None,
        property_name=prop.property_name if prop else None,
        affected_attribute=iss.affected_attribute,
        category=iss.category,
        severity=iss.severity,
        issue_title=iss.issue_title,
        issue_description=iss.issue_description,
        conflicting_values=iss.conflicting_values,
        suggested_action=iss.suggested_action,
        suggested_value=iss.suggested_value,
        ai_rationale=iss.ai_rationale,
        confidence_score=iss.confidence_score,
        status=iss.status,
        resolved_value=iss.resolved_value,
        resolution_comment=iss.resolution_comment,
        resolved_by_user=iss.resolved_by_user,
        resolved_at=iss.resolved_at,
        created_at=iss.created_at,
    )

# -----------------------------------------------------------------------------
# Portfolio Endpoints
# -----------------------------------------------------------------------------
@router.get("/portfolios", response_model=List[PortfolioResponse])
def list_portfolios(db: Session = Depends(get_db)):
    portfolios = db.query(PortfolioDB).order_by(PortfolioDB.created_at.desc()).all()
    return [_build_portfolio_response(p, db) for p in portfolios]

@router.post("/portfolios", response_model=PortfolioResponse)
def create_portfolio(payload: PortfolioCreate, db: Session = Depends(get_db)):
    portfolio = PortfolioDB(
        name=payload.name,
        description=payload.description
    )
    db.add(portfolio)
    db.commit()
    db.refresh(portfolio)
    return _build_portfolio_response(portfolio, db)

@router.get("/portfolios/{portfolio_id}", response_model=PortfolioResponse)
def get_portfolio(portfolio_id: str, db: Session = Depends(get_db)):
    p = db.query(PortfolioDB).filter(PortfolioDB.id == portfolio_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return _build_portfolio_response(p, db)

@router.delete("/portfolios/{portfolio_id}")
def delete_portfolio(portfolio_id: str, db: Session = Depends(get_db)):
    p = db.query(PortfolioDB).filter(PortfolioDB.id == portfolio_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    db.delete(p)
    db.commit()
    return {"message": f"Portfolio {portfolio_id} deleted successfully"}

@router.post("/portfolios/seed-sample", response_model=PortfolioResponse)
def seed_sample_portfolio(db: Session = Depends(get_db)):
    pipeline = IngestionPipeline(db)
    portfolio = pipeline.seed_sample_portfolio("data/sample_portfolio")
    return _build_portfolio_response(portfolio, db)

# -----------------------------------------------------------------------------
# Document Endpoints
# -----------------------------------------------------------------------------
@router.get("/portfolios/{portfolio_id}/documents", response_model=List[DocumentResponse])
def list_documents(portfolio_id: str, db: Session = Depends(get_db)):
    return db.query(DocumentDB).filter(DocumentDB.portfolio_id == portfolio_id).all()

@router.post("/portfolios/{portfolio_id}/documents/upload", response_model=DocumentResponse)
async def upload_document(
    portfolio_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    portfolio = db.query(PortfolioDB).filter(PortfolioDB.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    portfolio_dir = UPLOADS_DIR / portfolio_id
    portfolio_dir.mkdir(parents=True, exist_ok=True)

    dest_path = portfolio_dir / file.filename
    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    doc_ext = Path(file.filename).suffix.lower().replace(".", "")
    doc = DocumentDB(
        id=str(uuid.uuid4()),
        portfolio_id=portfolio_id,
        filename=file.filename,
        file_type=doc_ext,
        file_path=str(dest_path),
        file_size=dest_path.stat().st_size,
        status="uploaded"
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc

@router.post("/portfolios/{portfolio_id}/process", response_model=IngestionStatusResponse)
def process_portfolio_documents(portfolio_id: str, db: Session = Depends(get_db)):
    pipeline = IngestionPipeline(db)
    result = pipeline.process_portfolio(portfolio_id)
    return IngestionStatusResponse(**result)

@router.get("/documents/{document_id}/download")
def download_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not doc or not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="Document file not found")
    return FileResponse(
        path=doc.file_path,
        filename=doc.filename,
        media_type="application/octet-stream"
    )

# -----------------------------------------------------------------------------
# Property & Provenance Endpoints
# -----------------------------------------------------------------------------
@router.get("/portfolios/{portfolio_id}/properties", response_model=List[PropertyResponse])
def list_properties(
    portfolio_id: str,
    search: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    validation_status: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(PropertyDB).filter(PropertyDB.portfolio_id == portfolio_id)
    if state:
        query = query.filter(PropertyDB.state_province == state.upper())
    if validation_status:
        query = query.filter(PropertyDB.validation_status == validation_status)
    if search:
        s = f"%{search}%"
        query = query.filter(
            (PropertyDB.property_ref_id.ilike(s)) |
            (PropertyDB.property_name.ilike(s)) |
            (PropertyDB.address_line1.ilike(s)) |
            (PropertyDB.city.ilike(s))
        )
    props = query.order_by(PropertyDB.property_ref_id.asc()).all()

    # Count open issues per property
    open_issues = (
        db.query(IssueDB)
        .filter(IssueDB.portfolio_id == portfolio_id, IssueDB.status.in_(["open", "in_review"]))
        .all()
    )
    issue_counts: dict = {}
    for iss in open_issues:
        issue_counts[iss.property_id] = issue_counts.get(iss.property_id, 0) + 1

    results = []
    for p in props:
        res = PropertyResponse.model_validate(p)
        res.open_issues_count = issue_counts.get(p.id, 0)
        results.append(res)
    return results

@router.get("/properties/{property_id}", response_model=PropertyResponse)
def get_property(property_id: str, db: Session = Depends(get_db)):
    prop = (
        db.query(PropertyDB)
        .options(joinedload(PropertyDB.extracted_attributes), joinedload(PropertyDB.issues))
        .filter(PropertyDB.id == property_id)
        .first()
    )
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    
    doc_ids = list(set([a.document_id for a in prop.extracted_attributes]))
    docs = db.query(DocumentDB).filter(DocumentDB.id.in_(doc_ids)).all()
    doc_map = {d.id: d.filename for d in docs}

    attr_responses = [
        ExtractedAttributeResponse(
            id=a.id,
            property_id=a.property_id,
            document_id=a.document_id,
            document_filename=doc_map.get(a.document_id, "Unknown Document"),
            attribute_name=a.attribute_name,
            raw_value=a.raw_value,
            normalized_value=a.normalized_value,
            page_number=a.page_number,
            sheet_name=a.sheet_name,
            row_index=a.row_index,
            column_name=a.column_name,
            bounding_box=a.bounding_box,
            snippet_text=a.snippet_text,
            extraction_method=a.extraction_method,
            confidence_score=a.confidence_score,
            is_canonical=a.is_canonical,
            selection_reason=a.selection_reason,
            created_at=a.created_at
        )
        for a in prop.extracted_attributes
    ]

    prop_map = {prop.id: prop}
    issue_responses = [_build_issue_response(iss, prop_map) for iss in prop.issues]

    res = PropertyResponse.model_validate(prop)
    res.extracted_attributes = attr_responses
    res.issues = issue_responses
    res.open_issues_count = sum(1 for i in prop.issues if i.status in ("open", "in_review"))
    return res

@router.get("/properties/{property_id}/provenance", response_model=List[ExtractedAttributeResponse])
def get_property_provenance(property_id: str, db: Session = Depends(get_db)):
    attrs = db.query(ExtractedAttributeDB).filter(ExtractedAttributeDB.property_id == property_id).all()
    doc_ids = list(set([a.document_id for a in attrs]))
    docs = db.query(DocumentDB).filter(DocumentDB.id.in_(doc_ids)).all()
    doc_map = {d.id: d.filename for d in docs}

    return [
        ExtractedAttributeResponse(
            id=a.id,
            property_id=a.property_id,
            document_id=a.document_id,
            document_filename=doc_map.get(a.document_id, "Unknown Document"),
            attribute_name=a.attribute_name,
            raw_value=a.raw_value,
            normalized_value=a.normalized_value,
            page_number=a.page_number,
            sheet_name=a.sheet_name,
            row_index=a.row_index,
            column_name=a.column_name,
            bounding_box=a.bounding_box,
            snippet_text=a.snippet_text,
            extraction_method=a.extraction_method,
            confidence_score=a.confidence_score,
            is_canonical=a.is_canonical,
            selection_reason=a.selection_reason,
            created_at=a.created_at
        )
        for a in attrs
    ]

# -----------------------------------------------------------------------------
# Phase 2: Validation Issues & Quality Scoring Endpoints
# -----------------------------------------------------------------------------
@router.get("/portfolios/{portfolio_id}/issues", response_model=List[IssueResponse])
def list_portfolio_issues(
    portfolio_id: str,
    severity: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(IssueDB).filter(IssueDB.portfolio_id == portfolio_id)
    if severity:
        query = query.filter(IssueDB.severity == severity.lower())
    if category:
        query = query.filter(IssueDB.category == category.lower())
    if status:
        query = query.filter(IssueDB.status == status.lower())

    issues = query.all()
    props = db.query(PropertyDB).filter(PropertyDB.portfolio_id == portfolio_id).all()
    prop_map = {p.id: p for p in props}

    # Sort by severity rank (critical -> major -> minor) then property_ref_id
    sev_rank = {"critical": 0, "major": 1, "minor": 2}
    issues.sort(key=lambda i: (
        sev_rank.get(i.severity.lower(), 3),
        prop_map[i.property_id].property_ref_id if i.property_id in prop_map else ""
    ))

    results = [_build_issue_response(iss, prop_map) for iss in issues]
    if search:
        q = search.lower()
        results = [
            r for r in results
            if q in (r.property_ref_id or "").lower()
            or q in (r.property_name or "").lower()
            or q in r.issue_title.lower()
            or q in r.issue_description.lower()
            or q in r.affected_attribute.lower()
        ]
    return results

@router.get("/portfolios/{portfolio_id}/quality-score", response_model=QualityScoreBreakdownResponse)
def get_quality_score_breakdown(portfolio_id: str, db: Session = Depends(get_db)):
    portfolio = db.query(PortfolioDB).filter(PortfolioDB.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    scorer = QualityScoringEngine(db)
    breakdown = scorer.score_portfolio(portfolio_id)
    return QualityScoreBreakdownResponse(**breakdown)

@router.post("/portfolios/{portfolio_id}/validate")
def revalidate_portfolio(portfolio_id: str, db: Session = Depends(get_db)):
    portfolio = db.query(PortfolioDB).filter(PortfolioDB.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    pipeline = IngestionPipeline(db)
    return pipeline.validate_and_score_portfolio(portfolio_id)

@router.get("/portfolios/{portfolio_id}/evaluate")
def evaluate_portfolio_benchmark(portfolio_id: str, db: Session = Depends(get_db)):
    portfolio = db.query(PortfolioDB).filter(PortfolioDB.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    evaluator = PlatformEvaluator()
    return evaluator.evaluate_active_portfolio(db, portfolio_id)
