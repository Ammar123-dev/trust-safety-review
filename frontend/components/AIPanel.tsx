'use client'

import { useState } from 'react'
import type { AIAnalysis } from '@/lib/types'
import { api } from '@/lib/api'
import { ActionBadge, LiveBadge, MockedBadge, SeverityBadge } from './Badges'
import { RiskGauge } from './RiskGauge'

interface Props {
  analysis: AIAnalysis | null | undefined
  campaignId: string
  onRefresh: () => void
}

export function AIPanel({ analysis, campaignId, onRefresh }: Props) {
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleAnalyze() {
    setRunning(true)
    setError(null)
    try {
      await api.analyzeCampaign(campaignId)
      onRefresh()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Analysis failed')
    } finally {
      setRunning(false)
    }
  }

  if (!analysis) {
    return (
      <section className="rounded-lg border border-slate-200 bg-white p-6 space-y-4">
        <h2 className="font-semibold text-slate-800">AI Analysis</h2>
        <p className="text-sm text-slate-500">No analysis yet.</p>
        <button
          onClick={handleAnalyze}
          disabled={running}
          className="btn-primary"
        >
          {running ? 'Running…' : 'Run Analysis'}
        </button>
        {error && <p className="text-sm text-red-600">{error}</p>}
      </section>
    )
  }

  const confidencePct = Math.round(analysis.confidence * 100)

  return (
    <section className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-100">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4">
        <div className="flex items-center gap-2">
          <h2 className="font-semibold text-slate-800">AI Analysis</h2>
          {analysis.mocked ? <MockedBadge /> : <LiveBadge />}
        </div>
        <button
          onClick={handleAnalyze}
          disabled={running}
          className="text-xs text-slate-500 hover:text-slate-700 underline disabled:opacity-50"
        >
          {running ? 'Running…' : 'Re-run'}
        </button>
      </div>

      {/* Risk score + recommendation */}
      <div className="px-6 py-5 space-y-4">
        <RiskGauge score={analysis.risk_score} size="lg" />
        <div className="flex items-center gap-3">
          <span className="text-sm text-slate-500">Recommendation</span>
          <ActionBadge action={analysis.recommended_action} />
          <span className="ml-auto text-sm text-slate-500">
            Confidence{' '}
            <span className="font-semibold text-slate-700">{confidencePct}%</span>
          </span>
        </div>
      </div>

      {/* Summary */}
      <div className="px-6 py-4">
        <p className="text-sm text-slate-600 leading-relaxed">{analysis.summary}</p>
      </div>

      {/* Risk factors — the WHY for each flag */}
      {analysis.risk_factors.length > 0 && (
        <div className="px-6 py-4 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
            Risk Factors
          </h3>
          <div className="space-y-2">
            {analysis.risk_factors.map((f, i) => (
              <div key={i} className="rounded-md bg-slate-50 p-3 space-y-1">
                <div className="flex items-center gap-2">
                  <SeverityBadge severity={f.severity} />
                  <span className="text-sm font-medium text-slate-700">{f.factor}</span>
                </div>
                <p className="text-sm text-slate-500 pl-0.5">{f.explanation}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Policy flags */}
      {analysis.policy_flags.length > 0 && (
        <div className="px-6 py-4 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
            Policy Flags
          </h3>
          <div className="space-y-2">
            {analysis.policy_flags.map((f, i) => (
              <div key={i} className="flex items-start gap-2 text-sm">
                <span
                  className={`mt-0.5 h-2 w-2 flex-shrink-0 rounded-full ${f.triggered ? 'bg-red-500' : 'bg-slate-300'}`}
                />
                <div>
                  <span className="font-medium text-slate-700">{f.policy}</span>
                  {f.evidence && (
                    <p className="text-slate-500 mt-0.5">{f.evidence}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Duplicate signals */}
      <div className="px-6 py-4 space-y-2">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
          Duplicate Detection
        </h3>
        <div className="text-sm text-slate-600">
          <span className="font-medium">{analysis.duplicate_signals.similar_campaigns_found}</span>{' '}
          similar campaign(s) found — highest similarity{' '}
          <span className="font-medium">
            {Math.round(analysis.duplicate_signals.highest_similarity * 100)}%
          </span>
        </div>
        <p className="text-sm text-slate-500">{analysis.duplicate_signals.explanation}</p>
      </div>

      {/* Fraud signals */}
      {analysis.fraud_signals.length > 0 && (
        <div className="px-6 py-4 space-y-2">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
            Fraud Signals
          </h3>
          <ul className="space-y-1">
            {analysis.fraud_signals.map((s, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-slate-600">
                <span className="mt-1.5 h-1.5 w-1.5 flex-shrink-0 rounded-full bg-red-400" />
                {s}
              </li>
            ))}
          </ul>
        </div>
      )}

      {error && (
        <div className="px-6 py-3">
          <p className="text-sm text-red-600">{error}</p>
        </div>
      )}
    </section>
  )
}
