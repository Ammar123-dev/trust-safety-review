'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import type { AuditEntry, Campaign } from '@/lib/types'
import { api } from '@/lib/api'
import { ActionBadge } from '@/components/Badges'
import { AIPanel } from '@/components/AIPanel'
import { DeterministicPanel } from '@/components/DeterministicPanel'
import { ReviewPanel } from '@/components/ReviewPanel'
import { AuditTimeline } from '@/components/AuditTimeline'

interface Props {
  id: string
}

export function CampaignDetailClient({ id }: Props) {
  const [campaign, setCampaign] = useState<Campaign | null>(null)
  const [audit, setAudit] = useState<AuditEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchAll = useCallback(async () => {
    try {
      const [c, a] = await Promise.all([api.getCampaign(id), api.getAuditLog(id)])
      setCampaign(c)
      setAudit(a)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Load failed')
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => { fetchAll() }, [fetchAll])

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-8 w-1/2 bg-slate-200 rounded" />
        <div className="h-48 bg-slate-200 rounded-lg" />
        <div className="h-64 bg-slate-200 rounded-lg" />
      </div>
    )
  }

  if (error || !campaign) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        {error ?? 'Campaign not found.'}
        <br />
        <Link href="/" className="underline mt-2 inline-block">Back to queue</Link>
      </div>
    )
  }

  const fundingPct = campaign.goal_amount > 0
    ? Math.min(100, Math.round((campaign.raised_amount / campaign.goal_amount) * 100))
    : 0

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm text-slate-500">
        <Link href="/" className="hover:text-slate-700">Queue</Link>
        <span>/</span>
        <span className="text-slate-800 font-medium truncate">{campaign.title}</span>
      </div>

      {/* Campaign header */}
      <div className="rounded-lg border border-slate-200 bg-white p-6 space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <h1 className="text-xl font-bold text-slate-800 leading-snug">{campaign.title}</h1>
            <p className="text-sm text-slate-500 mt-1">
              {campaign.organizer} &middot; {campaign.country} &middot;{' '}
              <span className="capitalize">{campaign.category}</span>
            </p>
          </div>
          <ActionBadge action={campaign.status} />
        </div>

        <p className="text-sm text-slate-600 leading-relaxed">{campaign.description}</p>

        {/* Funding bar */}
        <div className="space-y-1">
          <div className="flex justify-between text-sm">
            <span className="font-medium text-slate-700">
              ${campaign.raised_amount.toLocaleString()} raised
            </span>
            <span className="text-slate-500">
              goal ${campaign.goal_amount.toLocaleString()} ({fundingPct}%)
            </span>
          </div>
          <div className="h-2 rounded-full bg-slate-200 overflow-hidden">
            <div
              className="h-full rounded-full bg-slate-600"
              style={{ width: `${fundingPct}%` }}
            />
          </div>
        </div>

        {/* Organizer history chips */}
        {campaign.organizer_history && (
          <div className="flex flex-wrap gap-2 pt-1">
            {campaign.organizer_history.verified_501c3 && (
              <span className="rounded-full bg-emerald-100 text-emerald-700 px-3 py-0.5 text-xs font-medium">
                Verified 501(c)(3)
              </span>
            )}
            {(campaign.organizer_history.prior_flags ?? 0) > 0 && (
              <span className="rounded-full bg-red-100 text-red-700 px-3 py-0.5 text-xs font-medium">
                {campaign.organizer_history.prior_flags} prior flag(s)
              </span>
            )}
            {campaign.organizer_history.years_on_platform != null && (
              <span className="rounded-full bg-slate-100 text-slate-600 px-3 py-0.5 text-xs font-medium">
                {campaign.organizer_history.years_on_platform}yr on platform
              </span>
            )}
            {(campaign.organizer_history.prior_campaigns ?? 0) > 0 && (
              <span className="rounded-full bg-slate-100 text-slate-600 px-3 py-0.5 text-xs font-medium">
                {campaign.organizer_history.prior_campaigns} prior campaign(s)
              </span>
            )}
            {campaign.payout_info?.account_verified === true && (
              <span className="rounded-full bg-emerald-100 text-emerald-700 px-3 py-0.5 text-xs font-medium">
                Payout verified
              </span>
            )}
            {campaign.payout_info?.account_verified === false && (
              <span className="rounded-full bg-amber-100 text-amber-700 px-3 py-0.5 text-xs font-medium">
                Payout unverified
              </span>
            )}
          </div>
        )}
      </div>

      {/* Two-column layout */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Left — AI panel + review panel */}
        <div className="lg:col-span-3 space-y-6">
          <AIPanel
            analysis={campaign.analysis}
            campaignId={campaign.id}
            onRefresh={fetchAll}
          />
          <ReviewPanel campaign={campaign} onRefresh={fetchAll} />
        </div>

        {/* Right — deterministic + audit */}
        <div className="lg:col-span-2 space-y-6">
          <DeterministicPanel flags={campaign.deterministic_flags} />
          <AuditTimeline entries={audit} />
        </div>
      </div>
    </div>
  )
}
