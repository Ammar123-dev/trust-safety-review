'use client'

import { useState } from 'react'
import type { DeterministicFlags } from '@/lib/types'
import { SeverityBadge } from './Badges'

interface Props {
  flags: DeterministicFlags | undefined
}

export function DeterministicPanel({ flags }: Props) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set())

  if (!flags) return null

  function toggle(i: number) {
    setExpanded(prev => {
      const next = new Set(prev)
      next.has(i) ? next.delete(i) : next.add(i)
      return next
    })
  }

  return (
    <section className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-100">
      <div className="px-6 py-4">
        <h2 className="font-semibold text-slate-800">Rules-Based Checks</h2>
        <p className="mt-0.5 text-xs text-slate-400">
          Deterministic — no AI involved. Run on raw campaign data every time.
        </p>
        {flags.triggered_count > 0 && (
          <div className="mt-2 flex items-center gap-2">
            <SeverityBadge severity={flags.top_severity} />
            <span className="text-sm text-slate-600">
              {flags.triggered_count} rule{flags.triggered_count !== 1 ? 's' : ''} triggered
            </span>
          </div>
        )}
      </div>

      <div className="divide-y divide-slate-100">
        {flags.flags.map((flag, i) => (
          <div key={flag.rule} className="px-6 py-3">
            <button
              onClick={() => toggle(i)}
              className="w-full flex items-center gap-3 text-left"
            >
              {/* triggered indicator */}
              <span
                className={`mt-0.5 h-2.5 w-2.5 flex-shrink-0 rounded-full ${
                  flag.triggered ? 'bg-red-500' : 'bg-emerald-400'
                }`}
              />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-sm font-medium text-slate-700">
                    {flag.rule.replace(/_/g, ' ')}
                  </span>
                  {flag.triggered && <SeverityBadge severity={flag.severity} />}
                </div>
                <p className="text-sm text-slate-500 mt-0.5 truncate">{flag.explanation}</p>
              </div>
              <span className="text-slate-300 text-xs flex-shrink-0">
                {expanded.has(i) ? '▲' : '▼'}
              </span>
            </button>

            {expanded.has(i) && (
              <div className="mt-3 ml-5 pl-3 border-l-2 border-slate-200 space-y-1">
                <p className="text-sm text-slate-600">{flag.explanation}</p>
                {flag.evidence && Object.keys(flag.evidence).length > 0 && (
                  <pre className="mt-2 text-xs bg-slate-50 rounded p-2 overflow-x-auto text-slate-500">
                    {JSON.stringify(flag.evidence, null, 2)}
                  </pre>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  )
}
