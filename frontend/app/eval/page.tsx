'use client'

import { useEffect, useState } from 'react'

interface CalibrationBin {
  bin: string
  avg_confidence: number
  agreement_rate: number | null
  analyses_count: number
  reviewed_count: number
}

interface Metrics {
  total_campaigns: number
  status_counts: Record<string, number>
  total_analyses: number
  mocked_analyses: number
  live_analyses: number
  total_reviews: number
  override_count: number
  override_rate: number | null
  agreement_count: number
  agreement_rate: number | null
  avg_ai_confidence: number | null
  recommendation_distribution: Record<string, number>
  decision_distribution: Record<string, number>
  risk_score_distribution: Record<string, number>
  confidence_calibration: CalibrationBin[]
}

function pct(rate: number | null) {
  if (rate === null) return '—'
  return `${Math.round(rate * 100)}%`
}

function StatCard({
  label,
  value,
  sub,
  color = 'slate',
}: {
  label: string
  value: string | number
  sub?: string
  color?: 'slate' | 'emerald' | 'red' | 'amber' | 'violet'
}) {
  const text: Record<string, string> = {
    slate: 'text-slate-800',
    emerald: 'text-emerald-600',
    red: 'text-red-600',
    amber: 'text-amber-600',
    violet: 'text-violet-600',
  }
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5">
      <p className="text-xs text-slate-400 uppercase tracking-wide font-medium">{label}</p>
      <p className={`text-3xl font-bold mt-1 ${text[color]}`}>{value}</p>
      {sub && <p className="text-xs text-slate-400 mt-1">{sub}</p>}
    </div>
  )
}

function HBar({
  label,
  value,
  max,
  color = 'bg-slate-500',
}: {
  label: string
  value: number
  max: number
  color?: string
}) {
  const w = max > 0 ? Math.round((value / max) * 100) : 0
  return (
    <div className="flex items-center gap-3 text-sm">
      <span className="w-32 text-right text-slate-500 flex-shrink-0 truncate">{label}</span>
      <div className="flex-1 h-5 bg-slate-100 rounded overflow-hidden">
        <div className={`h-full rounded ${color}`} style={{ width: `${w}%` }} />
      </div>
      <span className="w-8 text-right font-medium text-slate-700 flex-shrink-0">{value}</span>
    </div>
  )
}

const ACTION_COLORS: Record<string, string> = {
  approve: 'bg-emerald-400',
  reject: 'bg-red-400',
  escalate: 'bg-amber-400',
  review: 'bg-violet-400',
}

export default function EvalPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetch('/api/eval/metrics')
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json() as Promise<Metrics>
      })
      .then(d => { setMetrics(d); setLoading(false) })
      .catch(e => { setError(e.message); setLoading(false) })
  }, [])

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-xl font-bold text-slate-800">Evaluation</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Aggregate metrics for calibrating the AI pipeline against human judgment.
        </p>
      </div>

      {loading && <p className="text-sm text-slate-400 animate-pulse">Loading metrics…</p>}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load metrics: {error}
        </div>
      )}

      {metrics && (
        <>
          {/* Top stat cards */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
            <StatCard label="Campaigns" value={metrics.total_campaigns} />
            <StatCard
              label="Reviewed"
              value={(metrics.status_counts.approved ?? 0) + (metrics.status_counts.rejected ?? 0) + (metrics.status_counts.escalated ?? 0)}
              sub={`${metrics.status_counts.pending ?? 0} pending`}
            />
            <StatCard label="Analyses" value={metrics.total_analyses} />
            <StatCard
              label="Mocked"
              value={metrics.mocked_analyses}
              sub={metrics.live_analyses > 0 ? `${metrics.live_analyses} live` : 'all fixture'}
              color="slate"
            />
            <StatCard
              label="Override Rate"
              value={pct(metrics.override_rate)}
              sub={`${metrics.override_count} of ${metrics.total_reviews} reviews`}
              color={
                metrics.override_rate === null
                  ? 'slate'
                  : metrics.override_rate > 0.4
                  ? 'red'
                  : 'emerald'
              }
            />
            <StatCard
              label="Agreement Rate"
              value={pct(metrics.agreement_rate)}
              sub={`${metrics.agreement_count} agreed`}
              color={
                metrics.agreement_rate === null
                  ? 'slate'
                  : metrics.agreement_rate >= 0.7
                  ? 'emerald'
                  : 'amber'
              }
            />
          </div>

          {/* Override rate explanation */}
          <div className="rounded-lg border border-slate-200 bg-white p-5 space-y-1">
            <h2 className="font-semibold text-slate-800">Override Rate</h2>
            <p className="text-sm text-slate-500">
              Fraction of reviews where the human decision differed from the AI recommendation.
              High rates may signal systematic AI errors or policy gaps — the right signal to
              trigger model retraining or prompt updates.
            </p>
            <div className="mt-4 flex items-center gap-4">
              <div className="flex-1 h-6 rounded-full bg-slate-100 overflow-hidden">
                <div
                  className={`h-full rounded-full ${
                    (metrics.override_rate ?? 0) > 0.4 ? 'bg-red-400' : 'bg-emerald-400'
                  }`}
                  style={{ width: `${Math.round((metrics.override_rate ?? 0) * 100)}%` }}
                />
              </div>
              <span className="text-lg font-bold text-slate-700 w-16">
                {pct(metrics.override_rate)}
              </span>
            </div>
            {metrics.override_rate !== null && metrics.total_reviews > 0 && (
              <p className="text-xs text-slate-400">
                {metrics.override_count} override(s) in {metrics.total_reviews} total review(s)
              </p>
            )}
            {metrics.total_reviews === 0 && (
              <p className="text-xs text-slate-400 italic">
                No reviews submitted yet — submit decisions from the campaign detail pages.
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Confidence calibration */}
            <div className="rounded-lg border border-slate-200 bg-white p-5 space-y-4">
              <div>
                <h2 className="font-semibold text-slate-800">Confidence Calibration</h2>
                <p className="text-sm text-slate-500 mt-0.5">
                  Well-calibrated AI: higher confidence should correlate with higher human agreement.
                </p>
              </div>
              {metrics.confidence_calibration.length === 0 ? (
                <p className="text-sm text-slate-400 italic">No calibration data yet.</p>
              ) : (
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-xs text-slate-400 uppercase tracking-wide border-b border-slate-100">
                      <th className="text-left pb-2 font-medium">Confidence</th>
                      <th className="text-right pb-2 font-medium">Avg conf.</th>
                      <th className="text-right pb-2 font-medium">Agreement</th>
                      <th className="text-right pb-2 font-medium">Reviewed</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-50">
                    {metrics.confidence_calibration.map(b => (
                      <tr key={b.bin}>
                        <td className="py-2 text-slate-700 font-medium">{b.bin}</td>
                        <td className="py-2 text-right text-slate-600">
                          {Math.round(b.avg_confidence * 100)}%
                        </td>
                        <td className="py-2 text-right">
                          {b.agreement_rate !== null ? (
                            <span
                              className={
                                b.agreement_rate >= 0.7
                                  ? 'text-emerald-600 font-medium'
                                  : b.agreement_rate >= 0.4
                                  ? 'text-amber-600'
                                  : 'text-red-600'
                              }
                            >
                              {Math.round(b.agreement_rate * 100)}%
                            </span>
                          ) : (
                            <span className="text-slate-300">—</span>
                          )}
                        </td>
                        <td className="py-2 text-right text-slate-400">
                          {b.reviewed_count}/{b.analyses_count}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
              <p className="text-xs text-slate-400 border-t border-slate-100 pt-3">
                Avg AI confidence:{' '}
                <span className="font-medium text-slate-600">
                  {metrics.avg_ai_confidence !== null
                    ? `${Math.round(metrics.avg_ai_confidence * 100)}%`
                    : '—'}
                </span>
              </p>
            </div>

            {/* Recommendation + decision distributions */}
            <div className="space-y-4">
              <div className="rounded-lg border border-slate-200 bg-white p-5 space-y-3">
                <h2 className="font-semibold text-slate-800">AI Recommendations</h2>
                {(() => {
                  const max = Math.max(...Object.values(metrics.recommendation_distribution), 1)
                  return Object.entries(metrics.recommendation_distribution)
                    .sort(([, a], [, b]) => b - a)
                    .map(([action, count]) => (
                      <HBar
                        key={action}
                        label={action}
                        value={count}
                        max={max}
                        color={ACTION_COLORS[action] ?? 'bg-slate-400'}
                      />
                    ))
                })()}
              </div>

              <div className="rounded-lg border border-slate-200 bg-white p-5 space-y-3">
                <h2 className="font-semibold text-slate-800">Human Decisions</h2>
                {Object.keys(metrics.decision_distribution).length === 0 ? (
                  <p className="text-sm text-slate-400 italic">No decisions yet.</p>
                ) : (() => {
                  const max = Math.max(...Object.values(metrics.decision_distribution), 1)
                  return Object.entries(metrics.decision_distribution)
                    .sort(([, a], [, b]) => b - a)
                    .map(([action, count]) => (
                      <HBar
                        key={action}
                        label={action}
                        value={count}
                        max={max}
                        color={ACTION_COLORS[action] ?? 'bg-slate-400'}
                      />
                    ))
                })()}
              </div>
            </div>
          </div>

          {/* Risk score distribution */}
          <div className="rounded-lg border border-slate-200 bg-white p-5 space-y-3">
            <h2 className="font-semibold text-slate-800">Risk Score Distribution</h2>
            <p className="text-sm text-slate-500">Latest AI analysis per campaign.</p>
            {(() => {
              const max = Math.max(...Object.values(metrics.risk_score_distribution), 1)
              const colors: Record<string, string> = {
                'low (< 0.4)': 'bg-emerald-400',
                'medium (0.4–0.7)': 'bg-amber-400',
                'high (> 0.7)': 'bg-red-400',
              }
              return Object.entries(metrics.risk_score_distribution).map(([band, count]) => (
                <HBar
                  key={band}
                  label={band}
                  value={count}
                  max={max}
                  color={colors[band] ?? 'bg-slate-400'}
                />
              ))
            })()}
          </div>

          {/* Provider split note */}
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-5 text-sm text-slate-500 space-y-1">
            <p>
              <span className="font-medium text-slate-700">Provider split:</span>{' '}
              {metrics.mocked_analyses} mocked (FixtureProvider) /{' '}
              {metrics.live_analyses} live (OpenAI).{' '}
              {metrics.live_analyses === 0
                ? 'Set OPENAI_API_KEY and call /analyze to generate live analyses.'
                : 'Live analyses use gpt-4o-mini with structured output.'}
            </p>
          </div>
        </>
      )}
    </div>
  )
}
