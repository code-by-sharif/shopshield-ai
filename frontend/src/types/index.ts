export type ExtractionStatus = 'AVAILABLE' | 'UNAVAILABLE' | 'COULD_NOT_VERIFY';

export type SignalOutcome = 'PASS' | 'WARNING' | 'DANGER' | 'INFO';

export type RiskCategory =
  | 'LOW_RISK'
  | 'MEDIUM_RISK'
  | 'HIGH_RISK'
  | 'INSUFFICIENT_EVIDENCE';

export type PurchaseRecommendation =
  | 'BUY'
  | 'BUY_WITH_CAUTION'
  | 'AVOID'
  | 'INSUFFICIENT_INFORMATION';

export interface FieldProvenance {
  value: any;
  status: ExtractionStatus;
  source_method: string;
  source_url?: string | null;
  retrieval_timestamp?: string | null;
  is_derived?: boolean;
  uncertainty_note?: string | null;
  notes: string | null;
}

export interface ProductSpecification {
  name: string;
  value: string;
}

export interface CustomerReviewItem {
  author: string | null;
  rating: string | null;
  headline: string | null;
  body: string;
  date: string | null;
  verified_purchase: boolean | null;
}

export interface ExtractedProductData {
  title: FieldProvenance;
  image_url: FieldProvenance;
  brand: FieldProvenance;
  price: FieldProvenance;
  currency: FieldProvenance;
  seller: FieldProvenance;
  rating: FieldProvenance;
  review_count: FieldProvenance;
  availability: FieldProvenance;
  domain: FieldProvenance;
  canonical_url: FieldProvenance;
  page_description: FieldProvenance;
  warranty: FieldProvenance;
  return_policy: FieldProvenance;
  specifications: ProductSpecification[];
  customer_reviews: CustomerReviewItem[];
  is_https: boolean;
  has_structured_data: boolean;
  has_product_structured_data: boolean;
  raw_ld_types: string[];
}

export interface RiskSignal {
  signal_id: string;
  signal_name: string;
  category: string;
  outcome: SignalOutcome;
  score_impact: number;
  evidence: string;
  explanation: string;
  data_source: string;
  limitations: string;
}

export interface Precaution {
  level: string;
  title: string;
  description: string;
}

export interface EvidenceFinding {
  id: string;
  finding: string;
  category: string;
  outcome: SignalOutcome;
  supporting_evidence: string;
  source: string;
  why_it_matters: string;
  confidence_status: string;
  unresolved_limitations: string;
}

export interface DecisionRecommendation {
  verdict: PurchaseRecommendation;
  headline: string;
  explanation: string;
  supporting_reasons: string[];
  unresolved_concerns: string[];
}

export interface TrustAssessment {
  trust_score: number | null;
  status: string;
  interpretation: string;
  supporting_evidence: string[];
  negative_evidence: string[];
  unverified_fields: string[];
  methodology: string;
  limitations: string;
}

export interface CustomerSatisfactionAssessment {
  overall_published_rating: string | null;
  reported_total_review_count: string | null;
  reviews_analyzed_count: number;
  sample_reviews: CustomerReviewItem[];
  review_source: string;
  status: string;
  summary: string;
  review_reliability_status: string;
  review_reliability_explanation: string;
  review_analysis_limitations: string;
  disclaimer: string;
}

export interface ValueForMoneyAssessment {
  status: string;
  summary: string;
  explanation: string;
  listed_price_text: string | null;
  reference_data_available: boolean;
}

export interface ProductQualityAssessment {
  status: string;
  summary: string;
  materials: string | null;
  warranty: string | null;
  certifications: string[];
  specifications: ProductSpecification[];
  distinction_note: string;
}

export interface SellerAssessment {
  marketplace_host: string;
  seller_name: string | null;
  seller_type: string;
  identity_status: string;
  summary: string;
  distinction_note: string;
}

export interface LinkSecurityFinding {
  check_id: string;
  check_name: string;
  outcome: SignalOutcome;
  evidence: string;
  explanation: string;
  data_source: string;
  limitations: string;
}

export interface ThreatIntelligenceResult {
  provider: string;
  status: string;
  checked_at: string | null;
  details: string | null;
  matched_threats: string[];
}

export interface LinkSecurityAssessment {
  status: string;
  submitted_url: string;
  normalized_url: string | null;
  domain: string | null;
  scheme: string | null;
  is_https: boolean;
  findings: LinkSecurityFinding[];
  threat_intelligence: ThreatIntelligenceResult[];
  summary: string;
  checked_at: string;
  disclaimer: string;
}

export interface AccessRestrictedInfo {
  is_restricted: boolean;
  restriction_type: string | null;
  explanation: string;
  legitimately_retrieved_fields: string[];
  unavailable_fields: string[];
  fraud_disclaimer: string;
}

export interface AnalyzeResponse {
  submitted_url: string;
  final_url: string | null;

  link_security?: LinkSecurityAssessment | null;
  redirect_chain: string[];
  is_shortened_url: boolean;

  analysis_timestamp: string;
  analysis_status: string;

  http_status_code: number | null;
  error_code: string | null;
  error_message: string | null;

  extracted_data: ExtractedProductData;

  has_sufficient_evidence: boolean;
  risk_score: number | null;
  risk_category: RiskCategory;
  risk_summary: string;

  signals: RiskSignal[];
  precautions: Precaution[];

  purchase_recommendation?: DecisionRecommendation | null;
  trust_assessment?: TrustAssessment | null;
  customer_satisfaction?: CustomerSatisfactionAssessment | null;
  value_assessment?: ValueForMoneyAssessment | null;
  quality_assessment?: ProductQualityAssessment | null;
  seller_assessment?: SellerAssessment | null;

  evidence_explorer: EvidenceFinding[];
  access_restricted_info?: AccessRestrictedInfo | null;

  methodology_notes: string[];
  limitations_disclaimer: string;
}

export type UIState =
  | 'INITIAL'
  | 'VALIDATING'
  | 'ANALYZING'
  | 'SUCCESS'
  | 'INSUFFICIENT_EVIDENCE'
  | 'BLOCKED'
  | 'ERROR';