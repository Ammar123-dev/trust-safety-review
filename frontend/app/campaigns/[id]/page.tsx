// Server component: exports generateStaticParams for static export, delegates UI to client.
import { CampaignDetailClient } from './CampaignDetailClient'

export function generateStaticParams() {
  return [
    { id: 'camp_001' },
    { id: 'camp_002' },
    { id: 'camp_003' },
    { id: 'camp_004' },
  ]
}

export default function CampaignDetailPage({ params }: { params: { id: string } }) {
  return <CampaignDetailClient id={params.id} />
}
