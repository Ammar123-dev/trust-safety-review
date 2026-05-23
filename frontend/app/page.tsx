'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import type { Campaign } from '@/lib/types'
import { api } from '@/lib/api'
import { ActionBadge, MockedBadge, SeverityBadge } from '@/components/Badges'
import { RiskGauge } from '@/components/RiskGauge'

const CATEGORY_COLORS: Record<string, string> = {
  humanitarian: 'bg-blue-100 text-blue-700',
  emergency: 'bg-red-100 text-red-700',
  medical: 'bg-teal-100 text-teal-700',
  education: 'bg-violet-100 text-violet-700',
}

function categoryStyle(cat: string) {
  return CATEGORY_COLORS[cat] ?? 'bg-slate-100 text-slate-600'
}

function relativeTime(iso: string) {
  const ms = Date.now() - new Date(iso + 'Z').getTime()
  const h = Math.floor(ms / 3_600_000)
  if (h < 1) return 'just now'
  if (h < 24) return `${h}h ago`
  return `${Math.floor(h / 24)}d ago`
}

export default function QueuePage() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [sortBy, setSortBy] = useState<'risk' | 'time'>('risk')

  useEffect(() => {
    api.getCampaigns()
      .then(data => {
        setCampaigns(data)
        setLoading(false)
      })
      .catch(e => {
        setError(e.message)
        setLoading(false)
      })
  }, [])

  const sorted = [...campaigns].sort((a, b) => {
    if (sortBy === 'risk') return (b.risk_score ?? 0) - (a.risk_score ?? 0)
    return new Date(b.submitted_at).getTime() - new Date(a.submitted_at).getTime()
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Campaign Review Queue</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            {loading ? '…' : `${campaigns.length} campaigns`} — AI recommendations require human approval before any action is taken.
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm">
          <span className="text-slate-400">Sort:</span>
          {(['risk', 'time'] as const).map(s => (
            <button
              key={s}
              onClick={() => setSortBy(s)}
              className={`px-3 py-1 rounded-md ${sortBy === s ? 'bg-slate-800 text-white' : 'text-slate-600 hover:bg-slate-100'}`}
            >
              {s === 'risk' ? 'Risk ↓' : 'Newest'}
            </button>
          ))}
        </div>
      </div>

      {loading && (
        <div className="space-y-3">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-24 rounded-lg bg-slate-200 animate-pulse" />
          ))}
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load campaigns: {error}
        </div>
      )}

      {!loading && !error && (
        <div className="space-y-3">
          {sorted.map(c => (
            <Link key={c.id} href={`/campaigns/${c.id}/`} className="block group">
              <div className="rounded-lg border border-slate-200 bg-white p-5 hover:border-slate-300 hover:shadow-sm transition-all">
                <div className="flex items-start gap-4">
                  {/* Risk score */}
                  <div className="flex-shrink-0 w-28">
                    {c.risk_score != null ? (
                      <RiskGauge score={c.risk_score} />
                    ) : (
                      <span className="text-xs text-slate-400">No analysis</span>
                    )}
                  </div>

                  {/* Campaign info */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start gap-2 flex-wrap">
                      <p className="font-medium text-slate-800 group-hover:text-slate-600 truncate">
                        {c.title}
                      </p>
                      {c.mocked && <MockedBadge />}
                    </div>
                    <p className="text-sm text-slate-500 mt-0.5">
                      {c.organizer} &middot; {c.country}
                    </p>
                    <div className="flex items-center gap-2 mt-2 flex-wrap">
                      <span className={`rounded px-2 py-0.5 text-xs font-medium ${categoryStyle(c.category)}`}>
                        {c.category}
                      </span>
                      {c.recommended_action && <ActionBadge action={c.recommended_action} />}
                      <ActionBadge action={c.status} />
                      {(c.det_flags_triggered ?? 0) > 0 && (
                        <SeverityBadge severity={c.det_flags_severity ?? 'info'} />
                      )}
                    </div>
                  </div>

                  {/* Amounts + time */}
                  <div className="flex-shrink-0 text-right">
                    <p className="text-sm font-medium text-slate-700">
                      ${c.raised_amount.toLocaleString()}
                    </p>
                    <p className="text-xs text-slate-400">
                      of ${c.goal_amount.toLocaleString()}
                    </p>
                    <p className="text-xs text-slate-400 mt-1">
                      {relativeTime(c.submitted_at)}
                    </p>
                  </div>
                </div>

                {/* Deterministic flags row */}
                {(c.det_flags_triggered ?? 0) > 0 && (
                  <div className="mt-3 pt-3 border-t border-slate-100 flex items-center gap-1.5 text-xs text-slate-500">
                    <span className="h-1.5 w-1.5 rounded-full bg-red-400 flex-shrink-0" />
                    {c.det_flags_triggered} deterministic rule{c.det_flags_triggered !== 1 ? 's' : ''} triggered
                  </div>
                )}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
