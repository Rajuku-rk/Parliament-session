import { useState } from 'react'
import DataCard, { EmptyState } from '../common/DataCard'
import SourceBadge from '../common/SourceBadge'
import { Spinner, ErrorNote } from '../common/States'
import { useAsync } from '../../hooks/useAsync'
import { api } from '../../utils/api'
import { formatDate, formatNumber } from '../../utils/formatters'

const PAGE_SIZE = 15

export default function DebateList({ netaId }) {
  const [offset, setOffset] = useState(0)

  const { data, loading, error, retry } = useAsync(
    () => api.getActivity(netaId, { kind: 'debate', limit: PAGE_SIZE, offset }),
    [netaId, offset],
  )

  if (loading && !data) return <Spinner />
  if (error) return <ErrorNote message={error} onRetry={retry} />

  const items = data?.items || []
  const total = data?.total || 0

  return (
    <DataCard
      title="Debate record"
      description={
        total
          ? `${formatNumber(total)} entries naming this member, sessions 1–7`
          : 'From the Lok Sabha proceedings'
      }
      action={<SourceBadge url="https://sansad.in/ls/debates/digitized" name="sansad.in" />}
    >
      {items.length === 0 ? (
        <EmptyState>No debate entries naming this member.</EmptyState>
      ) : (
        <>
          {/* These two figures are not the same measure and will often differ:
              this list counts entries in the Lok Sabha proceedings that name the
              member, including procedural business, while PRS publishes its own
              debate metric. Saying so is better than quietly showing two numbers
              that look like they should match. */}
          <p className="mb-3 text-xs text-ink-400">
            Counted from entries in the House proceedings that name this member, including
            procedural business. This is a different measure from the debates figure PRS
            publishes, so the two numbers will not always agree.
          </p>

          <ul className="divide-y divide-ink-100">
            {items.map((item) => (
              <li key={item.id} className="py-2.5">
                <p className="text-sm text-ink-800">{item.title}</p>
                <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-400">
                  <span>{formatDate(item.activity_date)}</span>
                  {item.activity_type && (
                    <span className="rounded bg-ink-100 px-1.5 py-0.5">{item.activity_type}</span>
                  )}
                  {item.session_no && <span>Session {item.session_no}</span>}
                  {item.keywords?.slice(0, 3).map((keyword) => (
                    <span key={keyword} className="text-ink-500">
                      #{keyword}
                    </span>
                  ))}
                </div>
              </li>
            ))}
          </ul>

          {total > PAGE_SIZE && (
            <div className="mt-4 flex items-center justify-between">
              <button
                type="button"
                disabled={offset === 0 || loading}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                className="rounded-lg border border-ink-200 px-3 py-1.5 text-sm text-ink-700 transition enabled:hover:border-ink-400 disabled:opacity-40"
              >
                ← Newer
              </button>
              <span className="text-xs text-ink-400">
                {offset + 1}–{offset + items.length} of {formatNumber(total)}
              </span>
              <button
                type="button"
                disabled={offset + items.length >= total || loading}
                onClick={() => setOffset(offset + PAGE_SIZE)}
                className="rounded-lg border border-ink-200 px-3 py-1.5 text-sm text-ink-700 transition enabled:hover:border-ink-400 disabled:opacity-40"
              >
                Older →
              </button>
            </div>
          )}
        </>
      )}
    </DataCard>
  )
}
