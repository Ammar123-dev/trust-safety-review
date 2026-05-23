export interface RiskFactor {
  factor: string
  severity: 'high' | 'medium' | 'low'
  explanation: string
}

export interface PolicyFlag {
  policy: string
  triggered: boolean
  evidence: string
}

export interface DuplicateSignals {
  similar_campaigns_found: number
  highest_similarity: number
  explanation: string
}

export interface AIAnalysis {
  id: number
  risk_score: number
  risk_factors: RiskFactor[]
  recommended_action: string
  confidence: number
  summary: string
  policy_flags: PolicyFlag[]
  duplicate_signals: DuplicateSignals
  fraud_signals: string[]
  mocked: boolean
  created_at: string
}

export interface DeterministicFlag {
  rule: string
  triggered: boolean
  severity: string
  explanation: string
  evidence: Record<string, unknown>
}

export interface DeterministicFlags {
  triggered_count: number
  top_severity: string
  flags: DeterministicFlag[]
}

export interface OrganizerHistory {
  years_on_platform?: number
  prior_campaigns?: number
  prior_flags?: number
  verified_501c3?: boolean
  total_raised_usd?: number
  account_age_days?: number
  flag_notes?: string
  device_fingerprint_flags?: string[]
}

export interface PayoutInfo {
  bank_country?: string
  account_verified?: boolean
  routing_notes?: string
  ip_geolocation?: string
}

export interface Campaign {
  id: string
  title: string
  organizer: string
  category: string
  goal_amount: number
  raised_amount: number
  description?: string
  country: string
  status: string
  submitted_at: string
  media_urls?: string[]
  organizer_history?: OrganizerHistory
  payout_info?: PayoutInfo
  // list view only
  risk_score?: number
  recommended_action?: string
  mocked?: boolean
  det_flags_triggered?: number
  det_flags_severity?: string
  // detail view only
  deterministic_flags?: DeterministicFlags
  analysis?: AIAnalysis
}

export interface AuditEntry {
  id: number
  actor: string
  action: string
  details: Record<string, unknown>
  created_at: string
}

export interface ReviewRequest {
  reviewer_id: string
  decision: 'approve' | 'reject' | 'escalate'
  notes?: string
  override_reason?: string
  agreed_with_ai?: boolean
  disagreement_reasons?: string[]
}

export interface ReviewResponse {
  status: string
  review_id: number
  campaign_status: string
}
