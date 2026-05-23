'use client'

import { useState } from 'react'
import type { AuditEntry } from '@/lib/types'

interface Props {
  entries: AuditEntry[]
}

const ACTOR_STYLES: Record<string, string> = {
  system: 'bg-slate-400',
  ai: 'bg-violet-500',
}

function actorStyle(actor: string) {
  return ACTOR_STYLES[actor] ?? 'bg-emerald-500'
}

function formatTime(iso: string) {
  const d = new Date(iso + 'Z')
  return d.toLocaleString(undefined, {
    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

export function AuditTimeline({ entries }: Props) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set())

  function toggle(id: number) {
    setExpanded(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  return (
    <section className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-100">
      <div className="px-6 py-4">
        <h2 className="font-semibold text-slate-800">Audit Log</h2>
        <p className="mt-0.5 text-xs text-slate-400">Every action — system, AI, and human.</p>
      </div>
      <div className="px-6 py-4">
        <ol className="relative border-l border-slate-200 space-y-5">
          {entries.map(entry => (
            <li key={entry.id} className="ml-4">
              {/* dot */}
              <div
                className={`absolute -left-1.5 mt-1 h-3 w-3 rounded-full ring-2 ring-white ${actorStyle(entry.actor)}`}
              />
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-sm text-slate-700">
                    <span className="font-medium">{entry.actor}</span>
                    {' — '}
                    <span className="text-slate-500">{entry.action.replace(/_/g, ' ')}</span>
                  </p>
                  <p className="text-xs text-slate-400">{formatTime(entry.created_at)}</p>
                </div>
                {Object.keys(entry.details ?? {}).length > 0 && (
                  <button
                    onClick={() => toggle(entry.id)}
                    className="flex-shrink-0 text-xs text-slate-400 hover:text-slate-600 underline"
                  >
                    {expanded.has(entry.id) ? 'hide' : 'details'}
                  </button>
                )}
              </div>
              {expanded.has(entry.id) && (
                <pre className="mt-2 text-xs bg-slate-50 rounded p-2 overflow-x-auto text-slate-500">
                  {JSON.stringify(entry.details, null, 2)}
                </pre>
              )}
            </li>
          ))}
        </ol>
      </div>
    </section>
  )
}
