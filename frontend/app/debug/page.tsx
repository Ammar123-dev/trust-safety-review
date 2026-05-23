'use client'

/**
 * Hidden debug route — intentionally NOT linked in the main nav.
 * Access directly at /debug/
 *
 * Shows raw DB records, full per-agent outputs, orchestration traces,
 * and duplicate similarity scores as expandable JSON.
 * Must be protected (auth/IP allowlist) before production use.
 */

import { useEffect, useState } from 'react'

interface DebugData {
  _note: string
  system: { table_counts: Record<string, number> }
  duplicate_similarity_scores: unknown[]
  campaigns: CampaignDebug[]
}

interface CampaignDebug {
  campaign: Record<string, unknown>
  analyses: AnalysisDebug[]
  reviews: unknown[]
  audit_trace: unknown[]
}

interface AnalysisDebug {
  id: number
  campaign_id: string
  risk_score: number
  recommended_action: string
  confidence: number
  mocked: boolean
  agent_outputs: Record<string, unknown>
  [key: string]: unknown
}

// ── JSON viewer component ─────────────────────────────────────────────────────

function JsonBlock({
  label,
  data,
  defaultOpen = false,
  badge,
}: {
  label: string
  data: unknown
  defaultOpen?: boolean
  badge?: string
}) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="border border-slate-200 rounded-md overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-4 py-2.5 bg-slate-50 hover:bg-slate-100 transition-colors text-left"
      >
        <span className="font-mono text-sm font-medium text-slate-700">{label}</span>
        <div className="flex items-center gap-2">
          {badge && (
            <span className="text-xs bg-slate-200 text-slate-500 rounded px-1.5 py-0.5">
              {badge}
            </span>
          )}
          <span className="text-slate-400 text-xs">{open ? '▲ collapse' : '▼ expand'}</span>
        </div>
      </button>
      {open && (
        <pre className="overflow-x-auto text-xs text-slate-600 p-4 bg-white leading-relaxed">
          {JSON.stringify(data, null, 2)}
        </pre>
      )}
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function DebugPage() {
  const [data, setData] = useState<DebugData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetch('/api/debug/full')
      .then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() })
      .then((d: DebugData) => { setData(d); setLoading(false) })
      .catch(e => { setError(e.message); setLoading(false) })
  }, [])

  return (
    <div className="space-y-6 font-mono">
      {/* Header — deliberately understated, no link in main nav */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-lg font-bold text-slate-800">
            /debug{' '}
            <span className="text-xs font-normal text-red-500 ml-2 font-sans">
              not in nav — protect in production
            </span>
          </h1>
          <p className="text-xs text-slate-400 font-sans mt-0.5">
            Raw DB state · agent outputs · orchestration traces · duplicate scores
          </p>
        </div>
        <button
          onClick={() => window.location.reload()}
          className="text-xs text-slate-400 hover:text-slate-600 underline font-sans"
        >
          refresh
        </button>
      </div>

      {loading && <p className="text-sm text-slate-400 animate-pulse">Loading…</p>}
      {error && (
        <div className="rounded border border-red-200 bg-red-50 p-4 text-sm text-red-700 font-sans">
          {error}
        </div>
      )}

      {data && (
        <>
          {/* System overview */}
          <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-2">
            <p className="text-xs font-sans font-semibold text-slate-500 uppercase tracking-wide">
              System — table counts
            </p>
            <div className="flex flex-wrap gap-4">
              {Object.entries(data.system.table_counts).map(([table, count]) => (
                <div key={table} className="text-center">
                  <p className="text-2xl font-bold text-slate-700">{count}</p>
                  <p className="text-xs text-slate-400">{table}</p>
                </div>
              ))}
            </div>
            <p className="text-xs text-slate-400 font-sans border-t border-slate-100 pt-2">
              {data._note}
            </p>
          </div>

          {/* Duplicate similarity scores — extracted top-level for quick scan */}
          <div className="space-y-2">
            <p className="text-xs font-sans font-semibold text-slate-500 uppercase tracking-wide px-1">
              Duplicate Similarity Scores
            </p>
            {data.duplicate_similarity_scores.length === 0 ? (
              <p className="text-xs text-slate-400 px-1 font-sans">
                No campaigns with similarity &gt; 0 found.
              </p>
            ) : (
              <JsonBlock
                label="duplicate_similarity_scores"
                data={data.duplicate_similarity_scores}
                defaultOpen={true}
                badge={`${data.duplicate_similarity_scores.length} match(es)`}
              />
            )}
          </div>

          {/* Per-campaign sections */}
          {data.campaigns.map(cd => {
            const c = cd.campaign as Record<string, unknown>
            return (
              <div
                key={c.id as string}
                className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-100"
              >
                {/* Campaign header */}
                <div className="px-4 py-3 flex items-center justify-between gap-2">
                  <span className="font-bold text-slate-700 text-sm">
                    {c.id as string}
                  </span>
                  <span className="text-xs text-slate-400 font-sans truncate">
                    {c.title as string}
                  </span>
                  <span className={`text-xs rounded px-2 py-0.5 font-sans font-medium ${
                    c.status === 'pending'
                      ? 'bg-slate-100 text-slate-500'
                      : c.status === 'approved'
                      ? 'bg-emerald-100 text-emerald-700'
                      : c.status === 'rejected'
                      ? 'bg-red-100 text-red-700'
                      : 'bg-amber-100 text-amber-700'
                  }`}>
                    {c.status as string}
                  </span>
                </div>

                <div className="p-4 space-y-3">
                  {/* Raw campaign record */}
                  <JsonBlock label="campaign (raw DB record)" data={cd.campaign} />

                  {/* Analyses with agent outputs */}
                  {cd.analyses.length === 0 ? (
                    <p className="text-xs text-slate-400 font-sans">No analyses stored.</p>
                  ) : (
                    cd.analyses.map((a: AnalysisDebug) => (
                      <div key={a.id} className="space-y-2">
                        {/* Top-level analysis fields */}
                        <JsonBlock
                          label={`analysis #${a.id} — risk=${a.risk_score} action=${a.recommended_action} conf=${a.confidence} mocked=${a.mocked}`}
                          data={{
                            id: a.id,
                            risk_score: a.risk_score,
                            recommended_action: a.recommended_action,
                            confidence: a.confidence,
                            mocked: a.mocked,
                            summary: a.summary,
                            risk_factors: a.risk_factors,
                            policy_flags: a.policy_flags,
                            duplicate_signals: a.duplicate_signals,
                            fraud_signals: a.fraud_signals,
                          }}
                        />

                        {/* Per-agent outputs */}
                        {a.agent_outputs &&
                          Object.entries(a.agent_outputs).map(([agentName, output]) => (
                            <div key={agentName} className="ml-4">
                              <JsonBlock
                                label={`agent: ${agentName}`}
                                data={output}
                                badge={
                                  agentName === 'deterministic_flags'
                                    ? 'rules-based'
                                    : agentName === 'duplicate_detector'
                                    ? 'dup scores'
                                    : undefined
                                }
                              />
                            </div>
                          ))}
                      </div>
                    ))
                  )}

                  {/* Reviews + feedback */}
                  {cd.reviews.length > 0 && (
                    <JsonBlock
                      label={`reviews (${cd.reviews.length})`}
                      data={cd.reviews}
                      badge="human decisions"
                    />
                  )}

                  {/* Orchestration / audit trace */}
                  <JsonBlock
                    label={`audit_trace (${cd.audit_trace.length} entries)`}
                    data={cd.audit_trace}
                    badge="system → ai → human"
                  />
                </div>
              </div>
            )
          })}
        </>
      )}
    </div>
  )
}
