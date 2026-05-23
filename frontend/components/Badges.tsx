'use client'

export function SeverityBadge({ severity }: { severity: string }) {
  const styles: Record<string, string> = {
    high: 'bg-red-100 text-red-700 ring-red-200',
    medium: 'bg-amber-100 text-amber-700 ring-amber-200',
    low: 'bg-blue-100 text-blue-700 ring-blue-200',
    info: 'bg-slate-100 text-slate-600 ring-slate-200',
    none: 'bg-slate-100 text-slate-500 ring-slate-200',
  }
  return (
    <span
      className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${styles[severity] ?? styles.info}`}
    >
      {severity}
    </span>
  )
}

export function ActionBadge({ action }: { action: string }) {
  const styles: Record<string, string> = {
    approve: 'bg-emerald-100 text-emerald-700 ring-emerald-200',
    approved: 'bg-emerald-100 text-emerald-700 ring-emerald-200',
    reject: 'bg-red-100 text-red-700 ring-red-200',
    rejected: 'bg-red-100 text-red-700 ring-red-200',
    escalate: 'bg-amber-100 text-amber-700 ring-amber-200',
    escalated: 'bg-amber-100 text-amber-700 ring-amber-200',
    review: 'bg-purple-100 text-purple-700 ring-purple-200',
    pending: 'bg-slate-100 text-slate-600 ring-slate-200',
  }
  return (
    <span
      className={`inline-flex items-center rounded px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset uppercase tracking-wide ${styles[action] ?? styles.review}`}
    >
      {action}
    </span>
  )
}

export function MockedBadge() {
  return (
    <span
      title="Analysis produced by FixtureProvider (deterministic fixtures, not a live LLM call)"
      className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium bg-slate-200 text-slate-600 ring-1 ring-inset ring-slate-300"
    >
      <span className="h-1.5 w-1.5 rounded-full bg-slate-400" />
      Simulated
    </span>
  )
}

export function LiveBadge() {
  return (
    <span className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium bg-violet-100 text-violet-700 ring-1 ring-inset ring-violet-200">
      <span className="h-1.5 w-1.5 rounded-full bg-violet-500 animate-pulse" />
      Live AI
    </span>
  )
}
