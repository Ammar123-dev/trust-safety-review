'use client'

import { useState } from 'react'
import type { Campaign, ReviewRequest } from '@/lib/types'
import { api } from '@/lib/api'
import { ActionBadge } from './Badges'

interface Props {
  campaign: Campaign
  onRefresh: () => void
}

type Decision = 'approve' | 'reject' | 'escalate'

const DECISION_STYLES: Record<Decision, string> = {
  approve: 'bg-emerald-600 hover:bg-emerald-700 ring-emerald-700 text-white',
  reject: 'bg-red-600 hover:bg-red-700 ring-red-700 text-white',
  escalate: 'bg-amber-500 hover:bg-amber-600 ring-amber-600 text-white',
}

export function ReviewPanel({ campaign, onRefresh }: Props) {
  const aiRec = campaign.analysis?.recommended_action ?? null
  const isDecided = ['approved', 'rejected', 'escalated'].includes(campaign.status)

  const [decision, setDecision] = useState<Decision | null>(null)
  const [reviewerId, setReviewerId] = useState('')
  const [notes, setNotes] = useState('')
  const [overrideReason, setOverrideReason] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  const isOverride = decision !== null && aiRec !== null && decision !== aiRec
  const agreedWithAi = decision !== null && decision === aiRec

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!decision || !reviewerId.trim()) return

    setSubmitting(true)
    setError(null)
    try {
      const body: ReviewRequest = {
        reviewer_id: reviewerId.trim(),
        decision,
        notes: notes.trim() || undefined,
        override_reason: isOverride && overrideReason.trim() ? overrideReason.trim() : undefined,
        agreed_with_ai: agreedWithAi,
        disagreement_reasons: isOverride ? [aiRec ?? ''] : [],
      }
      await api.submitReview(campaign.id, body)
      setSuccess(true)
      onRefresh()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Submission failed')
    } finally {
      setSubmitting(false)
    }
  }

  if (isDecided) {
    return (
      <section className="rounded-lg border border-slate-200 bg-white p-6">
        <h2 className="font-semibold text-slate-800 mb-3">Decision</h2>
        <div className="flex items-center gap-2">
          <ActionBadge action={campaign.status} />
          <span className="text-sm text-slate-500">This campaign has been reviewed.</span>
        </div>
      </section>
    )
  }

  return (
    <section className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-100">
      <div className="px-6 py-4">
        <h2 className="font-semibold text-slate-800">Reviewer Decision</h2>
        {aiRec && (
          <div className="mt-1 flex items-center gap-2 text-sm text-slate-500">
            AI recommends <ActionBadge action={aiRec} />
          </div>
        )}
      </div>

      {success ? (
        <div className="px-6 py-6 text-center">
          <p className="text-emerald-600 font-medium">Decision submitted successfully.</p>
          <button
            onClick={() => { setSuccess(false); setDecision(null); setNotes(''); setOverrideReason(''); }}
            className="mt-2 text-sm text-slate-500 underline"
          >
            Submit another
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="px-6 py-5 space-y-4">
          {/* Decision buttons */}
          <div>
            <label className="block text-xs font-medium text-slate-500 uppercase tracking-wide mb-2">
              Decision
            </label>
            <div className="flex gap-2 flex-wrap">
              {(['approve', 'reject', 'escalate'] as Decision[]).map(d => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDecision(d)}
                  className={`flex-1 rounded-md px-4 py-2 text-sm font-semibold ring-1 transition-all ${
                    decision === d
                      ? DECISION_STYLES[d] + ' ring-offset-1'
                      : 'bg-white text-slate-600 ring-slate-300 hover:bg-slate-50'
                  }`}
                >
                  {d.charAt(0).toUpperCase() + d.slice(1)}
                </button>
              ))}
            </div>
          </div>

          {/* Override reason — shown when reviewer picks differently from AI */}
          {isOverride && (
            <div className="rounded-md bg-amber-50 border border-amber-200 p-3 space-y-2">
              <p className="text-xs font-medium text-amber-700">
                Override: AI recommended <strong>{aiRec}</strong> but you chose{' '}
                <strong>{decision}</strong>. Please explain.
              </p>
              <textarea
                value={overrideReason}
                onChange={e => setOverrideReason(e.target.value)}
                rows={2}
                placeholder="Reason for overriding AI recommendation…"
                className="w-full rounded border border-amber-300 bg-white px-3 py-2 text-sm text-slate-700 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-amber-400"
                required
              />
            </div>
          )}

          {/* Notes */}
          <div>
            <label className="block text-xs font-medium text-slate-500 uppercase tracking-wide mb-1">
              Notes
            </label>
            <textarea
              value={notes}
              onChange={e => setNotes(e.target.value)}
              rows={3}
              placeholder="Optional notes for the record…"
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-700 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-400"
            />
          </div>

          {/* Reviewer ID */}
          <div>
            <label className="block text-xs font-medium text-slate-500 uppercase tracking-wide mb-1">
              Reviewer ID
            </label>
            <input
              type="text"
              value={reviewerId}
              onChange={e => setReviewerId(e.target.value)}
              placeholder="e.g. reviewer_alice"
              required
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-700 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-400"
            />
          </div>

          {error && <p className="text-sm text-red-600">{error}</p>}

          <button
            type="submit"
            disabled={!decision || !reviewerId.trim() || submitting}
            className="w-full rounded-md bg-slate-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            {submitting ? 'Submitting…' : 'Submit Decision'}
          </button>

          <p className="text-xs text-center text-slate-400">
            AI never takes action — this human decision is final and logged.
          </p>
        </form>
      )}
    </section>
  )
}
