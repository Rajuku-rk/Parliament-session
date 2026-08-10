import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import DataCard from '../components/common/DataCard'
import Disclaimer from '../components/common/Disclaimer'
import SourceBadge from '../components/common/SourceBadge'
import { Spinner, ErrorNote } from '../components/common/States'
import { useAsync } from '../hooks/useAsync'
import { useDocumentMeta } from '../hooks/useDocumentMeta'
import { api } from '../utils/api'
import { CRIMINAL_DISCLAIMER } from '../utils/constants'
import { formatCrore, formatNumber, formatPercent } from '../utils/formatters'

/**
 * Rows are rendered exactly as recorded. Nothing here highlights a "better"
 * value, sorts by it, or totals the two sides into a score — the plan is
 * explicit that a comparison shows both sets of figures and declares no winner.
 */
const ROWS = [
  { label: 'Party', get: (n) => n.party || '—' },
  { label: 'Constituency', get: (n) => [n.constituency, n.state].filter(Boolean).join(', ') },
  { label: 'House', get: (n) => n.house || '—' },
  {
    label: 'Attendance',
    get: (n) => (n.metrics_tracked === false ? 'Not published' : formatPercent(n.attendance_percent)),
  },
  {
    label: 'Questions asked',
    get: (n) => (n.metrics_tracked === false ? 'Not published' : formatNumber(n.questions_asked)),
  },
  {
    label: 'Debates',
    get: (n) =>
      n.metrics_tracked === false ? 'Not published' : formatNumber(n.debates_participated),
  },
  { label: 'Declared assets', get: (n) => formatCrore(n.total_assets_cr) },
  { label: 'Declared liabilities', get: (n) => formatCrore(n.liabilities_cr) },
  { label: 'Cases in affidavit', get: (n) => formatNumber(n.criminal_cases) },
  { label: 'Education', get: (n) => n.education || '—' },
]

function Picker({ label, onPick }) {
  const [query, setQuery] = useState('')
  const { data, loading } = useAsync(
    () => (query.trim().length >= 2 ? api.searchNetas({ q: query.trim(), limit: 6 }) : { items: [] }),
    [query],
  )

  return (
    <div className="rounded-xl border border-dashed border-ink-300 p-4">
      <p className="text-sm font-medium text-ink-700">{label}</p>
      <input
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Search by name or constituency…"
        className="mt-2 w-full rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none focus:border-ink-400"
      />
      {loading && <p className="mt-2 text-xs text-ink-400">Searching…</p>}
      <ul className="mt-2 space-y-1">
        {(data?.items || []).map((neta) => (
          <li key={neta.id}>
            <button
              type="button"
              onClick={() => onPick(neta.id)}
              className="w-full rounded-lg px-2 py-1.5 text-left text-sm text-ink-700 transition hover:bg-ink-100"
            >
              {neta.name}
              <span className="text-ink-400">
                {' '}
                — {[neta.party, neta.constituency].filter(Boolean).join(', ')}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Column({ neta, onClear }) {
  return (
    <div className="min-w-0">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <Link
            to={`/neta/${neta.id}`}
            className="block truncate font-semibold text-ink-900 hover:underline"
          >
            {neta.name}
          </Link>
          <p className="truncate text-xs text-ink-400">
            {[neta.party, neta.constituency].filter(Boolean).join(' · ')}
          </p>
        </div>
        <button
          type="button"
          onClick={onClear}
          aria-label={`Remove ${neta.name}`}
          className="shrink-0 text-xs text-ink-400 hover:text-ink-700"
        >
          ✕
        </button>
      </div>
    </div>
  )
}

export default function Compare() {
  const [params, setParams] = useSearchParams()
  const a = params.get('a')
  const b = params.get('b')

  useDocumentMeta({
    title: 'Compare representatives',
    description:
      'Put two MPs’ official records side by side — attendance, questions, declared assets and affidavit records.',
  })

  const left = useAsync(() => api.getNeta(a), [a], { skip: !a })
  const right = useAsync(() => api.getNeta(b), [b], { skip: !b })

  const set = (key, value) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next)
  }

  const loading = (a && left.loading) || (b && right.loading)
  const error = left.error || right.error

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="text-2xl font-bold text-ink-900">Compare representatives</h1>
      <p className="mt-1 text-sm text-ink-500">
        The same official figures, side by side. NetaTrack does not rank them or name a better
        record — that judgement is yours.
      </p>

      {error && (
        <div className="mt-4">
          <ErrorNote message={error} />
        </div>
      )}

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {left.data ? (
          <div className="rounded-xl border border-ink-200 bg-white p-4">
            <Column neta={left.data} onClear={() => set('a', null)} />
          </div>
        ) : (
          <Picker label="First representative" onPick={(id) => set('a', id)} />
        )}
        {right.data ? (
          <div className="rounded-xl border border-ink-200 bg-white p-4">
            <Column neta={right.data} onClear={() => set('b', null)} />
          </div>
        ) : (
          <Picker label="Second representative" onPick={(id) => set('b', id)} />
        )}
      </div>

      {loading && <Spinner />}

      {left.data && right.data && (
        <div className="mt-6 space-y-4">
          <DataCard title="Side by side">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[520px] text-sm">
                <caption className="sr-only">
                  Official records for {left.data.name} and {right.data.name}
                </caption>
                <thead>
                  <tr className="border-b border-ink-100 text-left text-xs tracking-wide text-ink-400 uppercase">
                    <th className="pb-2 font-medium">Measure</th>
                    <th className="pb-2 font-medium">{left.data.name}</th>
                    <th className="pb-2 font-medium">{right.data.name}</th>
                  </tr>
                </thead>
                <tbody>
                  {ROWS.map((row) => (
                    <tr key={row.label} className="border-b border-ink-50 last:border-0">
                      <td className="py-2 text-ink-500">{row.label}</td>
                      <td className="py-2 text-ink-900">{row.get(left.data)}</td>
                      <td className="py-2 text-ink-900">{row.get(right.data)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mt-4 flex flex-wrap gap-2">
              <SourceBadge url={left.data.source_prs_url} name={`PRS — ${left.data.name}`} />
              <SourceBadge url={right.data.source_prs_url} name={`PRS — ${right.data.name}`} />
            </div>
          </DataCard>

          <Disclaimer tone="warning">{CRIMINAL_DISCLAIMER}</Disclaimer>
        </div>
      )}
    </div>
  )
}
