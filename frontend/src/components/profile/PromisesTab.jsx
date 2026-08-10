import DataCard, { EmptyState } from '../common/DataCard'
import SourceBadge from '../common/SourceBadge'
import { Spinner, ErrorNote } from '../common/States'
import { useNetaSection } from '../../hooks/useNeta'
import { PROMISE_STATUS } from '../../utils/constants'
import { formatDate } from '../../utils/formatters'

function StatusBadge({ status }) {
  const config = PROMISE_STATUS[status] || PROMISE_STATUS.unknown
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${config.className}`}
    >
      <span aria-hidden="true">{config.icon}</span>
      {config.label}
    </span>
  )
}

export default function PromisesTab({ netaId }) {
  const { data, loading, error, retry } = useNetaSection(netaId, 'promises')

  if (loading) return <Spinner />
  if (error) return <ErrorNote message={error} onRetry={retry} />

  const promises = data || []

  return (
    <DataCard
      title="Public promises"
      description="Statements on record, with the status we can verify from sources"
    >
      {promises.length === 0 ? (
        <EmptyState>No promises recorded for this representative yet.</EmptyState>
      ) : (
        <ul className="space-y-3">
          {promises.map((promise) => (
            <li key={promise.id} className="rounded-lg border border-ink-100 p-3">
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm text-ink-800">{promise.promise_text}</p>
                <StatusBadge status={promise.status} />
              </div>
              {promise.promise_hindi && (
                <p className="mt-1 text-sm text-ink-500">{promise.promise_hindi}</p>
              )}
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-ink-400">
                {promise.category && (
                  <span className="rounded bg-ink-100 px-1.5 py-0.5">{promise.category}</span>
                )}
                <span>Stated {formatDate(promise.date_made)}</span>
                <SourceBadge url={promise.source_url} name={promise.source_name} />
                {promise.evidence_url && (
                  <a
                    href={promise.evidence_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-ink-600 underline underline-offset-2 hover:text-ink-900"
                  >
                    Evidence
                  </a>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </DataCard>
  )
}
