import { Link } from 'react-router-dom'
import { formatCrore, formatPercent } from '../../utils/formatters'

function Initials({ name }) {
  const initials = name
    .split(' ')
    .slice(0, 2)
    .map((part) => part[0])
    .join('')
  return (
    <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-ink-100 text-lg font-semibold text-ink-500">
      {initials}
    </div>
  )
}

export default function NetaCard({ neta }) {
  return (
    <Link
      to={`/neta/${neta.id}`}
      className="flex gap-4 rounded-xl border border-ink-200 bg-white p-4 transition hover:border-ink-400 hover:shadow-sm"
    >
      {neta.photo_url ? (
        <img
          src={neta.photo_url}
          alt=""
          className="h-14 w-14 shrink-0 rounded-full object-cover"
          loading="lazy"
        />
      ) : (
        <Initials name={neta.name} />
      )}

      <div className="min-w-0 flex-1">
        <p className="truncate font-semibold text-ink-900">{neta.name}</p>
        {neta.name_hindi && <p className="truncate text-sm text-ink-400">{neta.name_hindi}</p>}
        <p className="mt-1 truncate text-sm text-ink-500">
          {[neta.party, neta.constituency, neta.state].filter(Boolean).join(' · ')}
        </p>

        <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-400">
          <span>
            Attendance{' '}
            <strong className="text-ink-700">
              {neta.metrics_tracked === false ? 'not published' : formatPercent(neta.attendance_percent)}
            </strong>
          </span>
          <span>
            Assets <strong className="text-ink-700">{formatCrore(neta.total_assets_cr)}</strong>
          </span>
          <span>
            Declared cases <strong className="text-ink-700">{neta.criminal_cases ?? '—'}</strong>
          </span>
        </div>
      </div>

      <span className="self-center rounded-full bg-ink-100 px-2 py-0.5 text-xs text-ink-500">
        {neta.house}
      </span>
    </Link>
  )
}
