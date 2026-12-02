export type UserRole = 'USER' | 'ADMIN';

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  is_email_verified: boolean;
  preferred_language: string;
  created_at: string;
  updated_at: string;
}

export interface EmailDeliveryStatus {
  delivered: boolean;
  mode: string;
  detail: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  csrf_token: string;
  user: UserProfile;
  email_delivery?: EmailDeliveryStatus | null;
}

export interface MessageResponse {
  message: string;
  email_delivery?: EmailDeliveryStatus | null;
}

export type RiskCategory =
  | 'HIGH RISK'
  | 'SUSPICIOUS INDICATORS FOUND'
  | 'NO KNOWN RED FLAGS YET — STAY CAUTIOUS';

export interface DetectedIndicator {
  code: string;
  category: string;
  title: string;
  severity: 'high' | 'medium' | 'low';
  description: string;
  matched_evidence: string[];
}

export interface UrlWarning {
  url: string;
  reason: string;
  severity: 'high' | 'medium' | 'low';
}

export interface SenderWarning {
  sender: string;
  reason: string;
  severity: 'high' | 'medium' | 'low';
}

export interface RecommendationsBundle {
  recommended_actions: string[];
  actions_to_avoid: string[];
}

export interface MessageAnalysisResponse {
  scan_id: string | null;
  saved_to_history: boolean;
  message_category: string;
  requested_language: string;
  detected_language: string;
  sender_information: string | null;
  risk_category: RiskCategory;
  risk_score: number;
  confidence: number;
  evidence_strength: 'strong' | 'moderate' | 'weak' | 'none';
  detected_indicators: DetectedIndicator[];
  highlighted_phrases: string[];
  explanation: string;
  sender_warnings: SenderWarning[];
  url_warnings: UrlWarning[];
  recommendations: RecommendationsBundle;
  limitations: string[];
  analysis_method: 'ai-assisted' | 'rule-based';
  detection_engine_version: string;
  ai_provider_status: string;
  analyzed_at: string;
}

export interface MessageInputPayload {
  message: string;
  category: string;
  language: string;
  sender_information?: string | null;
  save_to_history?: boolean;
}

export interface ScanHistoryItem {
  id: string;
  message_category: string;
  original_message: string;
  sender_information: string | null;
  requested_language: string;
  detected_language: string;
  risk_category: RiskCategory;
  risk_score: number;
  confidence: number;
  evidence_strength: string;
  detected_indicators: DetectedIndicator[];
  highlighted_phrases: string[];
  explanation: string;
  recommendations: RecommendationsBundle;
  limitations: string[];
  analysis_method: 'ai-assisted' | 'rule-based';
  detection_engine_version: string;
  created_at: string;
}

export interface ScanHistoryListResponse {
  items: ScanHistoryItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface SupportedLanguage {
  code: string;
  name: string;
  priority: string;
  status: string;
}

export type FeedbackType =
  | 'accurate'
  | 'false_positive'
  | 'false_negative'
  | 'unclear_explanation'
  | 'other';

export interface MessageFeedbackResponse {
  id: string;
  scan_id: string;
  user_id: string;
  feedback_type: FeedbackType;
  comment: string | null;
  created_at: string;
}

export interface GuestLocalScan {
  id: string;
  input: MessageInputPayload;
  report: MessageAnalysisResponse;
  created_at: string;
}

export interface OfficialResource {
  name: string;
  contact: string;
  url: string | null;
  purpose: string;
}

export interface BeforeYouActResponse {
  assessment_id: string | null;
  saved_to_history: boolean;
  scenario_type: string;
  situation_summary: string;
  risk_category: RiskCategory | 'ANALYSIS INCOMPLETE';
  risk_score: number;
  confidence: number;
  evidence_strength: 'strong' | 'moderate' | 'weak' | 'none';
  identified_risks: string[];
  immediate_safety_advice: string[];
  what_not_to_do: string[];
  safer_verification_steps: string[];
  official_resources: OfficialResource[];
  explanation: string;
  limitations: string[];
  analysis_method: 'ai-assisted' | 'rule-based';
  evaluated_at: string;
}

export interface URLIndicator {
  code: string;
  title: string;
  severity: 'high' | 'medium' | 'low';
  detail: string;
}

export interface URLAnalysisResponse {
  scan_id: string | null;
  saved_to_history: boolean;
  submitted_url: string;
  normalized_url: string;
  scheme: string;
  hostname: string;
  is_https: boolean;
  is_shortener: boolean;
  is_ip_host: boolean;
  has_homograph_risk: boolean;
  ssrf_blocked: boolean;
  ssrf_reason: string | null;
  risk_category: RiskCategory | 'ANALYSIS INCOMPLETE';
  risk_score: number;
  confidence: number;
  evidence_strength: 'strong' | 'moderate' | 'weak' | 'none';
  detected_indicators: URLIndicator[];
  explanation: string;
  recommended_actions: string[];
  actions_to_avoid: string[];
  limitations: string[];
  analysis_method: 'static-safe' | 'rule-based';
  analyzed_at: string;
}

export interface IncidentSummary {
  id: string;
  title: string;
  description: string;
  suspected_category: string;
  status: 'NEW' | 'ACTION_REQUIRED' | 'REPORTED' | 'FOLLOW_UP' | 'RESOLVED' | 'CLOSED';
  incident_date: string;
  notes: string | null;
  actions_taken: string[];
  created_at: string;
  updated_at: string;
}

export interface IncidentEvidenceItem {
  id: string;
  incident_id: string;
  evidence_type: string;
  label: string;
  raw_value: string;
  source: string;
  is_verified: boolean;
  extracted_indicators: Record<string, string[]>;
  linked_scan_id: string | null;
  observed_at: string;
  created_at: string;
}

export interface ThreatRelationshipItem {
  id: string;
  incident_id: string;
  source_evidence_id: string;
  target_evidence_id: string;
  relationship_type: string;
  confidence: number;
  explanation: string;
  is_validated: boolean;
  created_at: string;
}

export interface TimelineEventItem {
  id: string;
  incident_id: string;
  event_type: string;
  title: string;
  detail: string;
  event_at: string;
}

export interface GraphNode {
  id: string;
  kind: string;
  label: string;
  source: string;
  verified: boolean;
  indicators: Record<string, string[]>;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  relationship_type: string;
  confidence: number;
  explanation: string;
  validated: boolean;
}

export interface IncidentDetailResponse {
  incident: IncidentSummary;
  evidence: IncidentEvidenceItem[];
  relationships: ThreatRelationshipItem[];
  timeline: TimelineEventItem[];
  graph_nodes: GraphNode[];
  graph_edges: GraphEdge[];
  unverified_indicators: string[];
  disclaimer: string;
}
