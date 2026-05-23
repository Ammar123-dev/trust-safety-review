import type { AIAnalysis, AuditEntry, Campaign, ReviewRequest, ReviewResponse } from './types'

// Empty string = relative URLs (production, served by FastAPI on same origin).
// Set NEXT_PUBLIC_API_URL=http://localhost:8000 in .env.local for frontend dev mode.
const BASE = process.env.NEXT_PUBLIC_API_URL ?? ''

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init)
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw new Error(`API ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  getCampaigns: () => request<Campaign[]>('/api/campaigns'),

  getCampaign: (id: string) => request<Campaign>(`/api/campaigns/${id}`),

  analyzeCampaign: (id: string) =>
    request<AIAnalysis>(`/api/campaigns/${id}/analyze`, { method: 'POST' }),

  submitReview: (id: string, body: ReviewRequest) =>
    request<ReviewResponse>(`/api/reviews/${id}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  getAuditLog: (id: string) => request<AuditEntry[]>(`/api/audit/${id}`),
}
