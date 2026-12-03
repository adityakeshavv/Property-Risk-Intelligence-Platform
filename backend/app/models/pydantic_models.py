from typing import List, Optional, Any, Dict
from pydantic import BaseModel, ConfigDict
from datetime import datetime

class PortfolioBase(BaseModel):
    name: str
    description: Optional[str] = None

class PortfolioCreate(PortfolioBase):
    pass

class PortfolioResponse(PortfolioBase):
    id: str
    created_at: datetime
    updated_at: datetime
    document_count: Optional[int] = 0
    property_count: Optional[int] = 0
    total_insured_value: float = 0.0
    completeness_score: float = 0.0
    consistency_score: float = 0.0
    provenance_score: float = 0.0
    recency_score: float = 0.0
    overall_quality_score: float = 0.0
    open_issues_count: int = 0

    model_config = ConfigDict(from_attributes=True)

class DocumentResponse(BaseModel):
    id: str
    portfolio_id: str
    filename: str
    file_type: str
    file_size: int
    status: str
    page_count: int
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class BoundingBox(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float

class ExtractedAttributeResponse(BaseModel):
    id: str
    property_id: Optional[str] = None
    document_id: str
    document_filename: Optional[str] = None
    attribute_name: str
    raw_value: str
    normalized_value: Optional[Any] = None
    page_number: Optional[int] = None
    sheet_name: Optional[str] = None
    row_index: Optional[int] = None
    column_name: Optional[str] = None
    bounding_box: Optional[Dict[str, float]] = None
    snippet_text: Optional[str] = None
    extraction_method: str
    confidence_score: float
    is_canonical: bool
    selection_reason: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class IssueResponse(BaseModel):
    id: str
    portfolio_id: str
    property_id: str
    property_ref_id: Optional[str] = None
    property_name: Optional[str] = None
    affected_attribute: str
    category: str
    severity: str
    issue_title: str
    issue_description: str
    conflicting_values: Optional[List[Dict[str, Any]]] = None
    suggested_action: str
    suggested_value: Optional[str] = None
    ai_rationale: str
    confidence_score: float
    status: str
    resolved_value: Optional[str] = None
    resolution_comment: Optional[str] = None
    resolved_by_user: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class PropertyResponse(BaseModel):
    id: str
    portfolio_id: str
    property_ref_id: str
    property_name: str
    address_line1: str
    city: str
    state_province: str
    postal_code: str
    county: Optional[str] = None
    country: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    
    construction_class: Optional[str] = None
    construction_code_iso: Optional[str] = None
    construction_description: Optional[str] = None
    year_built: Optional[int] = None
    number_of_stories: Optional[int] = None
    square_footage: Optional[float] = None
    roof_geometry: Optional[str] = None
    roof_covering: Optional[str] = None
    roof_anchor: Optional[str] = None
    cladding_type: Optional[str] = None

    occupancy_code_rms: Optional[str] = None
    occupancy_description: Optional[str] = None
    occupancy_raw: Optional[str] = None
    number_of_occupants: Optional[int] = None

    sprinkler_system: Optional[bool] = None
    sprinkler_type: Optional[str] = None
    sprinkler_coverage_pct: Optional[float] = None
    fire_alarm_type: Optional[str] = None
    distance_to_hydrant_ft: Optional[float] = None
    distance_to_fire_station_miles: Optional[float] = None
    flood_protection_barriers: bool

    building_value: float
    contents_value: float
    business_interruption_value: float
    total_insured_value: float
    currency: str
    effective_date: Optional[str] = None
    expiration_date: Optional[str] = None

    last_survey_date: Optional[str] = None
    surveyor_name: Optional[str] = None
    hazard_notes: Optional[str] = None

    data_quality_score: float = 0.0
    validation_status: str = "unvalidated"
    open_issues_count: Optional[int] = 0
    
    created_at: datetime
    updated_at: datetime
    
    extracted_attributes: Optional[List[ExtractedAttributeResponse]] = None
    issues: Optional[List[IssueResponse]] = None

    model_config = ConfigDict(from_attributes=True)

class QualityScoreBreakdownResponse(BaseModel):
    portfolio_id: str
    overall_quality_score: float
    completeness_score: float
    consistency_score: float
    provenance_score: float
    recency_score: float
    projected_post_resolution_score: float
    total_properties: int
    validated_properties: int
    flagged_properties: int
    open_issues_total: int
    severity_breakdown: Dict[str, int]
    category_breakdown: Dict[str, int]
    weights: Dict[str, float]

class IngestionStatusResponse(BaseModel):
    portfolio_id: str
    status: str
    total_documents: int
    processed_documents: int
    total_properties: int
    total_observations: int
    total_issues_detected: int = 0
    overall_quality_score: float = 0.0
    message: Optional[str] = None
