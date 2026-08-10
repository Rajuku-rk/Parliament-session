import { useSearchParams } from 'react-router-dom'
import FilterBar from '../components/search/FilterBar'
import NetaCard from '../components/search/NetaCard'
import SearchBar from '../components/search/SearchBar'
import { Spinner, ErrorNote } from '../components/common/States'
import { useAsync } from '../hooks/useAsync'
import { api } from '../utils/api'
import { useDocumentMeta } from '../hooks/useDocumentMeta'

const PAGE_SIZE = 20

export default function SearchResults() {
  // The URL is the single source of truth, so results stay shareable
  // and the back button behaves.
  const [params, setParams] = useSearchParams()

  const q = params.get('q') || ''
  const state = params.get('state') || ''
  const party = params.get('party') || ''
  const house = params.get('house') || ''
  const offset = Number(params.get('offset')) || 0

  const update = (next) => {
    const merged = { q, state, party, house, offset: 0, ...next }
    const clean = Object.fromEntries(
      Object.entries(merged).filter(([, value]) => value !== '' && value !== 0),
    )
    setParams(clean)
  }

  // Filter permutations are near-duplicate pages; keep them out of the index
  // but let crawlers follow through to the profiles.
  useDocumentMeta({ title: q ? `Search: ${q}` : 'Search representatives', noIndex: true })

  const { data, loading, error, retry } = useAsync(
    () => api.searchNetas({ q: q || undefined, state, party, house, limit: PAGE_SIZE, offset }),
    [q, state, party, house, offset],
  )

  const items = data?.items || []
  const total = data?.total || 0
  const showing = offset + items.length

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <SearchBar initialValue={q} onSubmit={(value) => update({ q: value })} />

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <FilterBar
          filters={{ state, party, house }}
          onChange={(next) => update({ ...next, offset: 0 })}
        />
        {!loading && !error && (
          <p className="text-sm text-ink-400">
            {total === 0 ? 'No matches' : `${total} ${total === 1 ? 'result' : 'results'}`}
          </p>
        )}
      </div>

      <div className="mt-6">
        {loading && <Spinner />}
        {error && <ErrorNote message={error} onRetry={retry} />}

        {!loading && !error && items.length === 0 && (
          <div className="rounded-xl border border-dashed border-ink-200 py-12 text-center">
            <p className="text-ink-500">No representatives match this search.</p>
            <p className="mt-1 text-sm text-ink-400">
              Try a different spelling, or clear the filters.
            </p>
          </div>
        )}

        <div className="space-y-3">
          {items.map((neta) => (
            <NetaCard key={neta.id} neta={neta} />
          ))}
        </div>

        {(offset > 0 || showing < total) && (
          <div className="mt-6 flex items-center justify-between">
            <button
              type="button"
              disabled={offset === 0}
              onClick={() => update({ offset: Math.max(0, offset - PAGE_SIZE) })}
              className="rounded-lg border border-ink-200 bg-white px-3 py-2 text-sm text-ink-700 transition enabled:hover:border-ink-400 disabled:opacity-40"
            >
              ← Previous
            </button>
            <span className="text-sm text-ink-400">
              {offset + 1}–{showing} of {total}
            </span>
            <button
              type="button"
              disabled={showing >= total}
              onClick={() => update({ offset: offset + PAGE_SIZE })}
              className="rounded-lg border border-ink-200 bg-white px-3 py-2 text-sm text-ink-700 transition enabled:hover:border-ink-400 disabled:opacity-40"
            >
              Next →
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
