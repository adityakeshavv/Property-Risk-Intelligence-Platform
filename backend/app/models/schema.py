import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON
)
from sqlalchemy.orm import relationship
from backend.app.db.database import Base

class PortfolioDB(Base):
    __tablename__ = "portfolios"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Phase 2 Quality & Aggregation Scores
    total_insured_value = Column(Float, default=0.0)
    completeness_score = Column(Float, default=0.0)
    consistency_score = Column(Float, default=0.0)
    provenance_score = Column(Float, default=0.0)
    recency_score = Column(Float, default=0.0)
    overall_quality_score = Column(Float, default=0.0)
    open_issues_count = Column(Integer, default=0)

    documents = relationship("DocumentDB", back_populates="portfolio", cascade="all, delete-orphan")
    properties = relationship("PropertyDB", back_populates="portfolio", cascade="all, delete-orphan")
    issues = relationship("IssueDB", back_populates="portfolio", cascade="all, delete-orphan")

class DocumentDB(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    portfolio_id = Column(String(36), ForeignKey("portfolios.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)  # xlsx, csv, pdf
    file_path = Column(String(512), nullable=False)
    file_size = Column(Integer, default=0)
    status = Column(String(50), default="uploaded")  # uploaded, queued, parsing, completed, failed
    page_count = Column(Integer, default=1)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    portfolio = relationship("PortfolioDB", back_populates="documents")
    extracted_attributes = relationship("ExtractedAttributeDB", back_populates="document", cascade="all, delete-orphan")

class PropertyDB(Base):
    __tablename__ = "properties"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    portfolio_id = Column(String(36), ForeignKey("portfolios.id"), nullable=False)
    property_ref_id = Column(String(100), nullable=False, index=True)
    property_name = Column(String(255), nullable=False)
    address_line1 = Column(String(255), nullable=False)
    city = Column(String(100), nullable=False)
    state_province = Column(String(50), nullable=False)
    postal_code = Column(String(20), nullable=False)
    county = Column(String(100), nullable=True)
    country = Column(String(50), default="USA")
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Construction
    construction_class = Column(String(150), nullable=True)
    construction_code_iso = Column(String(50), nullable=True)
    construction_description = Column(Text, nullable=True)
    year_built = Column(Integer, nullable=True)
    number_of_stories = Column(Integer, nullable=True)
    square_footage = Column(Float, nullable=True)
    roof_geometry = Column(String(100), nullable=True)
    roof_covering = Column(String(100), nullable=True)
    roof_anchor = Column(String(100), nullable=True)
    cladding_type = Column(String(100), nullable=True)

    # Occupancy
    occupancy_code_rms = Column(String(100), nullable=True)
    occupancy_description = Column(String(255), nullable=True)
    occupancy_raw = Column(String(255), nullable=True)
    number_of_occupants = Column(Integer, nullable=True)

    # Protection (nullable sprinkler_system distinguishes missing vs explicitly NO)
    sprinkler_system = Column(Boolean, nullable=True, default=None)
    sprinkler_type = Column(String(150), nullable=True)
    sprinkler_coverage_pct = Column(Float, nullable=True)
    fire_alarm_type = Column(String(100), nullable=True)
    distance_to_hydrant_ft = Column(Float, nullable=True)
    distance_to_fire_station_miles = Column(Float, nullable=True)
    flood_protection_barriers = Column(Boolean, default=False)

    # Financial Values
    building_value = Column(Float, default=0.0)
    contents_value = Column(Float, default=0.0)
    business_interruption_value = Column(Float, default=0.0)
    total_insured_value = Column(Float, default=0.0)
    currency = Column(String(10), default="USD")
    effective_date = Column(String(50), nullable=True)
    expiration_date = Column(String(50), nullable=True)

    # Inspection / Metadata
    last_survey_date = Column(String(50), nullable=True)
    surveyor_name = Column(String(150), nullable=True)
    hazard_notes = Column(Text, nullable=True)

    # Phase 2 Validation & Quality State
    data_quality_score = Column(Float, default=0.0)
    validation_status = Column(String(50), default="unvalidated")  # unvalidated, flagged_exceptions, validated

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    portfolio = relationship("PortfolioDB", back_populates="properties")
    extracted_attributes = relationship("ExtractedAttributeDB", back_populates="property", cascade="all, delete-orphan")
    issues = relationship("IssueDB", back_populates="property", cascade="all, delete-orphan")

class ExtractedAttributeDB(Base):
    __tablename__ = "extracted_attributes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    property_id = Column(String(36), ForeignKey("properties.id"), nullable=True)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    attribute_name = Column(String(100), nullable=False, index=True)
    raw_value = Column(Text, nullable=False)
    normalized_value = Column(JSON, nullable=True)
    
    # 100% Provenance Fields
    page_number = Column(Integer, nullable=True)
    sheet_name = Column(String(100), nullable=True)
    row_index = Column(Integer, nullable=True)
    column_name = Column(String(100), nullable=True)
    bounding_box = Column(JSON, nullable=True)  # {"x0": float, "y0": float, "x1": float, "y1": float}
    snippet_text = Column(Text, nullable=True)
    extraction_method = Column(String(50), nullable=False)  # tabular_cell, regex, pdf_text_block, narrative_nlp, key_value
    confidence_score = Column(Float, default=1.0)
    is_canonical = Column(Boolean, default=False)
    selection_reason = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("DocumentDB", back_populates="extracted_attributes")
    property = relationship("PropertyDB", back_populates="extracted_attributes")

class IssueDB(Base):
    __tablename__ = "issues"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    portfolio_id = Column(String(36), ForeignKey("portfolios.id"), nullable=False, index=True)
    property_id = Column(String(36), ForeignKey("properties.id"), nullable=False, index=True)
    affected_attribute = Column(String(100), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    # Categories: arithmetic_mismatch, missing_required_field, cross_document_conflict,
    # invalid_format, unclassified_vocabulary, suspected_duplicate
    severity = Column(String(20), nullable=False, index=True)  # critical, major, minor

    issue_title = Column(String(255), nullable=False)
    issue_description = Column(Text, nullable=False)
    conflicting_values = Column(JSON, nullable=True)  # List of observation summaries with provenance

    suggested_action = Column(Text, nullable=False)
    suggested_value = Column(Text, nullable=True)
    ai_rationale = Column(Text, nullable=False)
    confidence_score = Column(Float, default=0.95)

    # Resolution tracking fields (populated during Phase 3 HITL workflow)
    status = Column(String(30), default="open", index=True)  # open, in_review, resolved, dismissed
    resolved_value = Column(Text, nullable=True)
    resolution_comment = Column(Text, nullable=True)
    resolved_by_user = Column(String(100), nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    portfolio = relationship("PortfolioDB", back_populates="issues")
    property = relationship("PropertyDB", back_populates="issues")
