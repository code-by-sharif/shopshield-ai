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


# ============================================================
# PRODUCT DATA MODELS
# ============================================================

class FieldProvenance(BaseModel):
    value: Optional[Any] = None
    status: ExtractionStatus = ExtractionStatus.UNAVAILABLE
    source_method: str = "Not Found"
    source_url: Optional[str] = None
    retrieval_timestamp: Optional[str] = None
    is_derived: bool = False
    uncertainty_note: Optional[str] = None
    notes: Optional[str] = None


class ProductSpecification(BaseModel):
    name: str
    value: str


class CustomerReviewItem(BaseModel):
    author: Optional[str] = None
    rating: Optional[str] = None
    headline: Optional[str] = None
    body: str
    date: Optional[str] = None
    verified_purchase: Optional[bool] = None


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
    customer_reviews: List[CustomerReviewItem] = Field(default_factory=list)

    is_https: bool = False
    has_structured_data: bool = False
    has_product_structured_data: bool = False
    raw_ld_types: List[str] = Field(default_factory=list)


# ============================================================
# EXISTING RISK ENGINE MODELS
# ============================================================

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
    level: str
    title: str
    description: str


class EvidenceFinding(BaseModel):
    id: str
    finding: str
    category: str
    outcome: SignalOutcome
    supporting_evidence: str
    source: str
    why_it_matters: str
    confidence_status: str
    unresolved_limitations: str


class DecisionRecommendation(BaseModel):
    verdict: PurchaseRecommendation
    headline: str
    explanation: str
    supporting_reasons: List[str] = Field(default_factory=list)
    unresolved_concerns: List[str] = Field(default_factory=list)


class TrustAssessment(BaseModel):
    trust_score: Optional[int] = None
    status: str
    interpretation: str
    supporting_evidence: List[str] = Field(default_factory=list)
    negative_evidence: List[str] = Field(default_factory=list)
    unverified_fields: List[str] = Field(default_factory=list)
    methodology: str
    limitations: str


class CustomerSatisfactionAssessment(BaseModel):
    overall_published_rating: Optional[str] = None
    reported_total_review_count: Optional[str] = None
    reviews_analyzed_count: int = 0
    sample_reviews: List[CustomerReviewItem] = Field(default_factory=list)
    review_source: str = "None"
    status: str
    summary: str
    review_reliability_status: str
    review_reliability_explanation: str
    review_analysis_limitations: str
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


class AccessRestrictedInfo(BaseModel):
    is_restricted: bool = False
    restriction_type: Optional[str] = None
    explanation: str
    legitimately_retrieved_fields: List[str] = Field(default_factory=list)
    unavailable_fields: List[str] = Field(default_factory=list)
    fraud_disclaimer: str


# ============================================================
# NEW: INDEPENDENT LINK SECURITY MODELS
# ============================================================

class LinkSecurityFinding(BaseModel):
    check_id: str
    check_name: str
    outcome: SignalOutcome
    evidence: str
    explanation: str
    data_source: str
    limitations: str


class ThreatIntelligenceResult(BaseModel):
    provider: str

    # MATCH, NO_MATCH, NOT_CONFIGURED, UNAVAILABLE, ERROR
    status: str

    checked_at: Optional[str] = None
    details: Optional[str] = None
    matched_threats: List[str] = Field(default_factory=list)


class LinkSecurityAssessment(BaseModel):
    # SAFE means no known concerning indicators were detected.
    # It is NOT a guarantee that a URL is harmless.
    # Other possible statuses: CAUTION, DANGEROUS, UNVERIFIED.

    status: str

    submitted_url: str
    normalized_url: Optional[str] = None

    domain: Optional[str] = None
    scheme: Optional[str] = None

    is_https: bool = False

    findings: List[LinkSecurityFinding] = Field(
        default_factory=list
    )

    threat_intelligence: List[ThreatIntelligenceResult] = Field(
        default_factory=list
    )

    summary: str
    checked_at: str

    disclaimer: str


# ============================================================
# API REQUEST MODEL
# ============================================================

class AnalyzeRequest(BaseModel):
    url: str


# ============================================================
# API RESPONSE MODEL
# ============================================================

class AnalyzeResponse(BaseModel):
    submitted_url: str
    final_url: Optional[str] = None

    # Independent pre-click security assessment
    link_security: Optional[LinkSecurityAssessment] = None

    redirect_chain: List[str] = Field(default_factory=list)
    is_shortened_url: bool = False

    analysis_timestamp: str
    analysis_status: str

    http_status_code: Optional[int] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None

    # Extracted product details
    extracted_data: ExtractedProductData

    # Evidence and risk engine
    has_sufficient_evidence: bool
    risk_score: Optional[int] = None
    risk_category: RiskCategory
    risk_summary: str

    signals: List[RiskSignal] = Field(default_factory=list)
    precautions: List[Precaution] = Field(default_factory=list)

    # Decision assistant assessments
    purchase_recommendation: Optional[DecisionRecommendation] = None
    trust_assessment: Optional[TrustAssessment] = None

    customer_satisfaction: Optional[CustomerSatisfactionAssessment] = None
    value_assessment: Optional[ValueForMoneyAssessment] = None
    quality_assessment: Optional[ProductQualityAssessment] = None
    seller_assessment: Optional[SellerAssessment] = None

    # Evidence explorer
    evidence_explorer: List[EvidenceFinding] = Field(default_factory=list)

    # Website access restrictions
    access_restricted_info: Optional[AccessRestrictedInfo] = None

    # Methodology and transparency
    methodology_notes: List[str] = Field(default_factory=list)
    limitations_disclaimer: str


# ============================================================
# HEALTH RESPONSE
# ============================================================

class HealthResponse(BaseModel):
    status: str
    project: str
    tagline: str = "Shop smarter. Verify before you buy."
    version: str
    timestamp: str