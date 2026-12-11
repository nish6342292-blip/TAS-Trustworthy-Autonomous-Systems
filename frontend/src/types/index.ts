export interface Investigation {
  id: string
  title: string
  description: string
  research_question: string
  category: string
  status: string
  creator_address?: string | null
  assessment_hash?: string | null
  assessment_summary?: string | null
  confidence: number
  on_chain_id?: string | null
  tx_hash?: string | null
  created_at: string
  updated_at: string
  evidence_count: number
  claim_count: number
  contradiction_count: number
  verification_count: number
}

export interface Evidence {
  id: string
  investigation_id: string
  source_ref: string
  content_hash: string
  evidence_type: string
  integrity_ok: boolean
  collector?: string | null
  on_chain_id?: string | null
  collected_at: string
  content_preview?: string | null
}

export interface Claim {
  id: string
  investigation_id: string
  text: string
  source_ref: string
  confidence: number
  support_ids: string[]
  contradict_ids: string[]
  status: string
  created_at: string
}

export interface Contradiction {
  id: string
  investigation_id: string
  claim_a_id: string
  claim_b_id: string
  evidence_ids: string[]
  contradiction_type: string
  explanation: string
  confidence: number
  status: string
  created_at: string
}

export interface AgentEvent {
  id: string
  investigation_id: string
  agent_name: string
  event_type: string
  message: string
  payload?: Record<string, unknown> | null
  created_at: string
}

export interface Report {
  investigation_id: string
  title: string
  status: string
  summary: string
  confidence: number
  assessment_hash?: string | null
  claims: Claim[]
  contradictions: Contradiction[]
  evidence_hashes: string[]
  agent_timeline: AgentEvent[]
  disclaimer: string
}

export interface AnalyticsOverview {
  total_investigations: number
  total_evidence: number
  total_claims: number
  total_contradictions: number
  total_verifications: number
  total_disputes: number
  open_investigations: number
  verified_investigations: number
  blockchain_connected: boolean
  network: string
  realm_path: string
}

export interface BlockchainStatus {
  connected: boolean
  network: string
  chain_id: string
  rpc: string
  realm_path: string
  message: string
}
