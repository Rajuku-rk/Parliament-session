import SourceBadge from '../common/SourceBadge'
import { ageFrom, formatDate } from '../../utils/formatters'

export default function ProfileHeader({ neta }) {
  const age = ageFrom(neta.dob)

  return (
    <div className="rounded-xl border border-ink-200 bg-white p-5">
      <div className="flex flex-col gap-5 sm:flex-row">
        {neta.photo_url ? (
          <img
            src={neta.photo_url}
            alt={neta.name}
            className="h-24 w-24 shrink-0 rounded-xl object-cover"
          />
        ) : (
          <div className="flex h-24 w-24 shrink-0 items-center justify-center rounded-xl bg-ink-100 text-3xl text-ink-300">
            👤
          </div>
        )}

        <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-bold text-ink-900">{neta.name}</h1>
          {neta.name_hindi && <p className="text-lg text-ink-500">{neta.name_hindi}</p>}

          <p className="mt-2 text-sm text-ink-600">
            {[neta.party, neta.constituency, neta.state].filter(Boolean).join(' · ')}
          </p>

          <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-1 text-sm sm:grid-cols-4">
            <div>
              <dt className="text-xs text-ink-400">House</dt>
              <dd className="text-ink-800">{neta.house || '—'}</dd>
            </div>
            <div>
              <dt className="text-xs text-ink-400">Term from</dt>
              <dd className="text-ink-800">{formatDate(neta.term_start)}</dd>
            </div>
            <div>
              <dt className="text-xs text-ink-400">Age</dt>
              <dd className="text-ink-800">{age ? `${age} years` : '—'}</dd>
            </div>
            <div>
              <dt className="text-xs text-ink-400">Education</dt>
              <dd className="truncate text-ink-800">{neta.education || '—'}</dd>
            </div>
          </dl>

          <div className="mt-4 flex flex-wrap items-center gap-2">
            <SourceBadge url={neta.source_prs_url} name="PRS India" />
            <SourceBadge url={neta.source_myneta_url} name="MyNeta" />
            <SourceBadge url={neta.source_eci_url} name="ECI affidavit" />
          </div>
        </div>
      </div>

      {neta.last_data_refresh && (
        <p className="mt-4 border-t border-ink-100 pt-3 text-xs text-ink-400">
          Data last refreshed {formatDate(neta.last_data_refresh)}
        </p>
      )}
    </div>
  )
}
