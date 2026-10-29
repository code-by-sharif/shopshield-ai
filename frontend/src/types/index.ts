export type ExtractionStatus = 'AVAILABLE' | 'UNAVAILABLE' | 'COULD_NOT_VERIFY';

export type SignalOutcome = 'PASS' | 'WARNING' | 'DANGER' | 'INFO';

export type RiskCategory = 'LOW_RISK' | 'MEDIUM_RISK' | 'HIGH_RISK' | 'INSUFFICIENT_EVIDENCE';

export interface FieldProvenance {
  value: any;
  status: ExtractionStatus;
  source_method: string;
  notes: string | null;
}

export interface ExtractedProductData {
  title: FieldProvenance;
  price: FieldProvenance;
  currency: FieldProvenance;
  seller: FieldProvenance;
  rating: FieldProvenance;
  review_count: FieldProvenance;
  availability: FieldProvenance;
  domain: FieldProvenance;
  canonical_url: FieldProvenance;
  page_description: FieldProvenance;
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
