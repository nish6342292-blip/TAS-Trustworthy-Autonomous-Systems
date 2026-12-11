const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '')

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || res.statusText)
  }
  return res.json()
}

export const api = {
  health: () => request<{ status: string }>('/health'),
  overview: () => request<import('../types').AnalyticsOverview>('/api/analytics/overview'),
  listInvestigations: () => request<import('../types').Investigation[]>('/api/investigations'),
  getInvestigation: (id: string) => request<any>(`/api/investigations/${id}`),
  createInvestigation: (body: {
    title: string
    description?: string
    research_question?: string
    category?: string
    evidence_texts?: string[]
    source_refs?: string[]
  }) => request<import('../types').Investigation>('/api/investigations', {
    method: 'POST',
    body: JSON.stringify(body),
  }),
  runInvestigation: (id: string) =>
    request<import('../types').Report>(`/api/investigations/${id}/run`, { method: 'POST' }),
  getReport: (id: string) => request<import('../types').Report>(`/api/investigations/${id}/report`),
  getContradictions: (id: string) =>
    request<import('../types').Contradiction[]>(`/api/investigations/${id}/contradictions`),
  getEvidence: (id: string) =>
    request<import('../types').Evidence[]>(`/api/investigations/${id}/evidence`),
  getGraph: (id: string) => request<{ nodes: any[]; edges: any[] }>(`/api/investigations/${id}/contradiction-graph`),
  verify: (id: string, body: { assessment_id: string; reviewer: string; verdict: string; comment?: string }) =>
    request(`/api/investigations/${id}/verify`, { method: 'POST', body: JSON.stringify(body) }),
  dispute: (id: string, body: { assessment_id: string; challenger: string; reason: string }) =>
    request(`/api/investigations/${id}/disputes`, { method: 'POST', body: JSON.stringify(body) }),
  blockchainStatus: () => request<import('../types').BlockchainStatus>('/api/blockchain/status'),
  getBundle: (id: string) => request<any>(`/api/investigations/${id}/bundle`),
}
