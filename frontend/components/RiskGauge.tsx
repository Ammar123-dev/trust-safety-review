'use client'

interface Props {
  score: number
  size?: 'sm' | 'lg'
}

function riskColor(score: number) {
  if (score >= 0.7) return { bar: 'bg-red-500', text: 'text-red-600', label: 'High Risk' }
  if (score >= 0.4) return { bar: 'bg-amber-500', text: 'text-amber-600', label: 'Medium Risk' }
  return { bar: 'bg-emerald-500', text: 'text-emerald-600', label: 'Low Risk' }
}

export function RiskGauge({ score, size = 'sm' }: Props) {
  const { bar, text, label } = riskColor(score)
  const pct = Math.round(score * 100)

  if (size === 'lg') {
    return (
      <div className="space-y-2">
        <div className="flex items-baseline justify-between">
          <span className={`text-4xl font-bold tabular-nums ${text}`}>{pct}</span>
          <span className={`text-sm font-medium ${text}`}>/ 100 — {label}</span>
        </div>
        <div className="h-4 rounded-full bg-slate-200 overflow-hidden">
          <div
            className={`h-full rounded-full ${bar} transition-all duration-500`}
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>
    )
  }

  return (
    <div className="flex items-center gap-2 min-w-[120px]">
      <div className="flex-1 h-2 rounded-full bg-slate-200 overflow-hidden">
        <div className={`h-full rounded-full ${bar}`} style={{ width: `${pct}%` }} />
      </div>
      <span className={`text-sm font-semibold tabular-nums ${text}`}>{pct}</span>
    </div>
  )
}
