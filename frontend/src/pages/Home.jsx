import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import SearchBar from '../components/search/SearchBar'
import { useAsync } from '../hooks/useAsync'
import { api } from '../utils/api'
import { formatNumber } from '../utils/formatters'

function StatsBar() {
  const { t } = useTranslation()
  const { data } = useAsync(() => api.getCounts(), [])

  const stats = [
    [t('home.lokSabha'), data?.lok_sabha],
    [t('home.rajyaSabha'), data?.rajya_sabha],
    [t('home.mlas'), data?.mla],
    [t('home.states'), data?.states],
  ]

  return (
    <dl className="mx-auto mt-10 grid max-w-2xl grid-cols-2 gap-4 sm:grid-cols-4">
      {stats.map(([label, value]) => (
        <div key={label} className="text-center">
          <dd className="text-2xl font-bold text-ink-900">
            {value === undefined ? '—' : formatNumber(value)}
          </dd>
          <dt className="text-xs text-ink-400">{label}</dt>
        </div>
      ))}
    </dl>
  )
}

export default function Home() {
  const { t } = useTranslation()
  const navigate = useNavigate()

  const handleSearch = (query) => {
    navigate(query ? `/search?q=${encodeURIComponent(query)}` : '/search')
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-16">
      <div className="text-center">
        <h1 className="text-3xl font-bold text-ink-900 sm:text-4xl">{t('home.headline')}</h1>
        <p className="mt-2 text-lg text-ink-500">{t('home.subhead')}</p>
        <p className="mx-auto mt-4 max-w-xl text-sm text-ink-400">{t('home.intro')}</p>
      </div>

      <div className="mx-auto mt-8 max-w-2xl">
        <SearchBar size="lg" autoFocus onSubmit={handleSearch} />
      </div>

      <StatsBar />

      <div className="mt-14 grid gap-4 sm:grid-cols-3">
        {[
          ['📊', t('home.sourcesTitle'), t('home.sourcesBody')],
          ['🔗', t('home.citedTitle'), t('home.citedBody')],
          ['⚖️', t('home.neutralTitle'), t('home.neutralBody')],
        ].map(([icon, title, body]) => (
          <div key={title} className="rounded-xl border border-ink-200 bg-white p-4">
            <span className="text-xl" aria-hidden="true">
              {icon}
            </span>
            <h2 className="mt-2 font-semibold text-ink-900">{title}</h2>
            <p className="mt-1 text-sm text-ink-500">{body}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
