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

class PurchaseRecommendation(str, Enum):
    BUY = "BUY"
    BUY_WITH_CAUTION = "BUY_WITH_CAUTION"
    AVOID = "AVOID"
    INSUFFICIENT_INFORMATION = "INSUFFICIENT_INFORMATION"

class FieldProvenance(BaseModel):
    value: Optional[Any] = None
    status: ExtractionStatus = ExtractionStatus.UNAVAILABLE
    source_method: str = "Not Found"
    notes: Optional[str] = None

class ProductSpecification(BaseModel):
    name: str
    value: str

class ExtractedProductData(BaseModel):
    title: FieldProvenance = Field(default_factory=FieldProvenance)
    image_url: FieldProvenance = Field(default_factory=FieldProvenance)
    brand: FieldProvenance = Field(default_factory=FieldProvenance)
    price: FieldProvenance = Field(default_factory=FieldProvenance)
    currency: FieldProvenance = Field(default_factory=FieldProvenance)
    seller: FieldProvenance = Field(default_factory=FieldProvenance)
    rating: FieldProvenance = Field(default_factory=FieldProvenance)
    review_count: FieldProvenance = Field(default_factory=FieldProvenance)
    availability: FieldProvenance = Field(default_factory=FieldProvenance)
    domain: FieldProvenance = Field(default_factory=FieldProvenance)
    canonical_url: FieldProvenance = Field(default_factory=FieldProvenance)
    page_description: FieldProvenance = Field(default_factory=FieldProvenance)
    warranty: FieldProvenance = Field(default_factory=FieldProvenance)
    return_policy: FieldProvenance = Field(default_factory=FieldProvenance)
    specifications: List[ProductSpecification] = Field(default_factory=list)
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

class DecisionRecommendation(BaseModel):
    verdict: PurchaseRecommendation
    headline: str
    explanation: str
    supporting_reasons: List[str] = Field(default_factory=list)
    unresolved_concerns: List[str] = Field(default_factory=list)

class TrustAssessment(BaseModel):
    trust_score: Optional[int] = None  # 0 to 100, None if insufficient evidence
    status: str
    interpretation: str
    supporting_evidence: List[str] = Field(default_factory=list)
    negative_evidence: List[str] = Field(default_factory=list)
    unverified_fields: List[str] = Field(default_factory=list)
    methodology: str
    limitations: str

class CustomerSatisfactionAssessment(BaseModel):
    rating_value: Optional[str] = None
    review_count: Optional[str] = None
    status: str
    summary: str
    review_reliability_status: str
    review_reliability_explanation: str
    disclaimer: str

class ValueForMoneyAssessment(BaseModel):
    status: str
    summary: str
    explanation: str
    listed_price_text: Optional[str] = None
    reference_data_available: bool = False

class ProductQualityAssessment(BaseModel):
    status: str
    summary: str
    materials: Optional[str] = None
    warranty: Optional[str] = None
    certifications: List[str] = Field(default_factory=list)
    specifications: List[ProductSpecification] = Field(default_factory=list)
    distinction_note: str

class SellerAssessment(BaseModel):
    marketplace_host: str
    seller_name: Optional[str] = None
    seller_type: str
    identity_status: str
    summary: str
    distinction_note: str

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
    
    # Upgraded Decision Engine assessments
    purchase_recommendation: Optional[DecisionRecommendation] = None
    trust_assessment: Optional[TrustAssessment] = None
    customer_satisfaction: Optional[CustomerSatisfactionAssessment] = None
    value_assessment: Optional[ValueForMoneyAssessment] = None
    quality_assessment: Optional[ProductQualityAssessment] = None
    seller_assessment: Optional[SellerAssessment] = None

    # Scientific & Transparency notes
    methodology_notes: List[str] = Field(default_factory=list)
    limitations_disclaimer: str

class HealthResponse(BaseModel):
    status: str
    project: str
    version: str
    timestamp: str
