from enum import Enum
from typing import Optional, List, Any
from pydantic import BaseModel, Field

class ExtractionStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    COULD_NOT_VERIFY = "COULD_NOT_VERIFY"

class SignalOutcome(str, Enum):
    PASS = "PASS"
    WARNING = "WARNING"
    DANGER = "DANGER"
    INFO = "INFO"

class RiskCategory(str, Enum):
    LOW_RISK = "LOW_RISK"
    MEDIUM_RISK = "MEDIUM_RISK"
    HIGH_RISK = "HIGH_RISK"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"

class FieldProvenance(BaseModel):
    value: Optional[Any] = None
    status: ExtractionStatus = ExtractionStatus.UNAVAILABLE
    source_method: str = "Not Found"
    notes: Optional[str] = None

class ExtractedProductData(BaseModel):
    title: FieldProvenance = Field(default_factory=FieldProvenance)
    price: FieldProvenance = Field(default_factory=FieldProvenance)
    currency: FieldProvenance = Field(default_factory=FieldProvenance)
    seller: FieldProvenance = Field(default_factory=FieldProvenance)
    rating: FieldProvenance = Field(default_factory=FieldProvenance)
    review_count: FieldProvenance = Field(default_factory=FieldProvenance)
    availability: FieldProvenance = Field(default_factory=FieldProvenance)
    domain: FieldProvenance = Field(default_factory=FieldProvenance)
    canonical_url: FieldProvenance = Field(default_factory=FieldProvenance)
    page_description: FieldProvenance = Field(default_factory=FieldProvenance)
    is_https: bool = False
    has_structured_data: bool = False
    raw_ld_types: List[str] = Field(default_factory=list)

class RiskSignal(BaseModel):
    signal_id: str
    signal_name: str
    category: str
    outcome: SignalOutcome
    score_impact: int
    evidence: str
    explanation: str
    data_source: str
    limitations: str

class Precaution(BaseModel):
    level: str  # ADVISORY, WARNING, CRITICAL
    title: str
    description: str

class AnalyzeRequest(BaseModel):
    url: str

class AnalyzeResponse(BaseModel):
    submitted_url: str
    final_url: Optional[str] = None
    analysis_timestamp: str
    analysis_status: str  # SUCCESS, PARTIAL_EXTRACTION, INSUFFICIENT_EVIDENCE, BLOCKED, ERROR
    http_status_code: Optional[int] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    
    # Extracted product details with provenance
    extracted_data: ExtractedProductData
    
    # Evidence & Risk Engine results
    has_sufficient_evidence: bool
    risk_score: Optional[int] = None  # 0 to 100, None if insufficient evidence
    risk_category: RiskCategory
    risk_summary: str
    signals: List[RiskSignal] = Field(default_factory=list)
    precautions: List[Precaution] = Field(default_factory=list)
    
    # Scientific & Transparency notes
    methodology_notes: List[str] = Field(default_factory=list)
    limitations_disclaimer: str

class HealthResponse(BaseModel):
    status: str
    project: str
    version: str
    timestamp: str
