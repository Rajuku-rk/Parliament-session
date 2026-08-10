import { lazy, Suspense } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import ProfileHeader from '../components/profile/ProfileHeader'
import OverviewTab from '../components/profile/OverviewTab'
import ParliamentTab from '../components/profile/ParliamentTab'
import BackgroundTab from '../components/profile/BackgroundTab'
import PromisesTab from '../components/profile/PromisesTab'
import MediaTab from '../components/profile/MediaTab'
import ElectionHistory from '../components/profile/ElectionHistory'
import DebateList from '../components/profile/DebateList'
import AiChat from '../components/ai/AiChat'
import Scorecard from '../components/profile/Scorecard'
import { useTranslation } from 'react-i18next'
import { Spinner, ErrorNote } from '../components/common/States'
import { useNeta } from '../hooks/useNeta'
import { useDocumentMeta, usePersonSchema } from '../hooks/useDocumentMeta'

// Recharts is ~400kB of the bundle and only this tab needs it, so it loads
// on demand rather than on every page view.
const MpladsTab = lazy(() => import('../components/profile/MpladsTab'))

const TABS = [
  { id: 'overview', icon: '📊' },
  { id: 'parliament', icon: '🏛️' },
  { id: 'background', icon: '💰' },
  { id: 'promises', icon: '🗳️' },
  { id: 'media', icon: '📺' },
  { id: 'mplads', icon: '🗺️' },
]

export default function NetaProfile() {
  const { t } = useTranslation()
  const { id } = useParams()
  const [params, setParams] = useSearchParams()
  const active = TABS.some((tab) => tab.id === params.get('tab')) ? params.get('tab') : 'overview'

  const { data: neta, loading, error, retry } = useNeta(id)

  // Plan's SEO format: "[Name] — Parliament Record, Attendance, Assets"
  useDocumentMeta(
    neta
      ? {
          title: `${neta.name} — Parliament record, attendance, assets`,
          description: `${neta.name}${neta.party ? `, ${neta.party}` : ''}${
            neta.constituency ? `, MP for ${neta.constituency}` : ''
          }. Attendance, questions asked, declared assets and affidavit records from official sources.`,
        }
      : {},
  )
  usePersonSchema(neta)

  if (loading) return <Spinner className="py-24" />

  if (error) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <ErrorNote message={error} onRetry={retry} />
        <Link to="/search" className="mt-4 inline-block text-sm text-ink-600 hover:underline">
          ← {t('profile.back')}
        </Link>
      </div>
    )
  }

  if (!neta) return null

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <Link to="/search" className="text-sm text-ink-400 hover:text-ink-700">
        ← {t('profile.back')}
      </Link>

      <div className="mt-3">
        <ProfileHeader neta={neta} />
      </div>

      <div className="mt-6 flex gap-1 overflow-x-auto border-b border-ink-200">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setParams({ tab: tab.id })}
            className={`shrink-0 border-b-2 px-3 py-2 text-sm font-medium transition ${
              active === tab.id
                ? 'border-accent-500 text-ink-900'
                : 'border-transparent text-ink-400 hover:text-ink-700'
            }`}
          >
            {tab.icon} {t(`profile.tabs.${tab.id}`)}
          </button>
        ))}
      </div>

      <div className="mt-5 space-y-4">
        {active === 'overview' && (
          <>
            <OverviewTab neta={neta} />
            <AiChat neta={neta} />
            <Scorecard netaId={id} />
            <ElectionHistory netaId={id} />
          </>
        )}
        {active === 'parliament' && (
          <>
            <ParliamentTab netaId={id} />
            <DebateList netaId={id} />
          </>
        )}
        {active === 'background' && <BackgroundTab netaId={id} />}
        {active === 'promises' && <PromisesTab netaId={id} />}
        {active === 'media' && <MediaTab netaId={id} />}
        {active === 'mplads' && (
          <Suspense fallback={<Spinner />}>
            <MpladsTab netaId={id} />
          </Suspense>
        )}
      </div>
    </div>
  )
}
