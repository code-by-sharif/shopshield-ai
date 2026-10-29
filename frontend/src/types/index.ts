export type ExtractionStatus = 'AVAILABLE' | 'UNAVAILABLE' | 'COULD_NOT_VERIFY';

export type SignalOutcome = 'PASS' | 'WARNING' | 'DANGER' | 'INFO';

export type RiskCategory = 'LOW_RISK' | 'MEDIUM_RISK' | 'HIGH_RISK' | 'INSUFFICIENT_EVIDENCE';

export type PurchaseRecommendation = 'BUY' | 'BUY_WITH_CAUTION' | 'AVOID' | 'INSUFFICIENT_INFORMATION';

export interface FieldProvenance {
  value: any;
  status: ExtractionStatus;
  source_method: string;
  notes: string | null;
}

export interface ProductSpecification {
  name: string;
  value: string;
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
  is_https: boolean;
  has_structured_data: boolean;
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
  level: 'ADVISORY' | 'WARNING' | 'CRITICAL' | string;
  title: string;
  description: string;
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
  rating_value: string | null;
  review_count: string | null;
  status: string;
  summary: string;
  review_reliability_status: string;
  review_reliability_explanation: string;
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

export interface AnalyzeResponse {
  submitted_url: string;
  final_url: string | null;
  analysis_timestamp: string;
  analysis_status: 'SUCCESS' | 'PARTIAL_EXTRACTION' | 'INSUFFICIENT_EVIDENCE' | 'BLOCKED' | 'ERROR';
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
  
  // Upgraded Decision Assistant modules
  purchase_recommendation?: DecisionRecommendation;
  trust_assessment?: TrustAssessment;
  customer_satisfaction?: CustomerSatisfactionAssessment;
  value_assessment?: ValueForMoneyAssessment;
  quality_assessment?: ProductQualityAssessment;
  seller_assessment?: SellerAssessment;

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
