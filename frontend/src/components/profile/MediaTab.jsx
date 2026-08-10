import DataCard, { EmptyState } from '../common/DataCard'
import Disclaimer from '../common/Disclaimer'
import { Spinner, ErrorNote } from '../common/States'
import { useNetaSection } from '../../hooks/useNeta'
import { MEDIA_TYPE_LABELS } from '../../utils/constants'
import { formatDate, sourceHost } from '../../utils/formatters'

export default function MediaTab({ netaId }) {
  const { data, loading, error, retry } = useNetaSection(netaId, 'media')

  if (loading) return <Spinner />
  if (error) return <ErrorNote message={error} onRetry={retry} />

  const items = data || []

  return (
    <DataCard title="Speeches, rallies and interviews">
      <Disclaimer className="mb-4">
        NetaTrack does not host or re-upload any media. Every entry opens the original
        publisher&apos;s page.
      </Disclaimer>

      {items.length === 0 ? (
        <EmptyState>No media links curated for this representative yet.</EmptyState>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {items.map((item) => (
            <li key={item.id}>
              <a
                href={item.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex h-full gap-3 rounded-lg border border-ink-100 p-3 transition hover:border-ink-300 hover:bg-ink-50"
              >
                {item.thumbnail_url ? (
                  <img
                    src={item.thumbnail_url}
                    alt=""
                    loading="lazy"
                    className="h-16 w-24 shrink-0 rounded object-cover"
                  />
                ) : (
                  <div className="flex h-16 w-24 shrink-0 items-center justify-center rounded bg-ink-100 text-ink-300">
                    ▶
                  </div>
                )}
                <div className="min-w-0">
                  <p className="text-sm font-medium text-ink-900">{item.title}</p>
                  <p className="mt-1 text-xs text-ink-400">
                    {[
                      MEDIA_TYPE_LABELS[item.type] || 'Media',
                      item.source_name || sourceHost(item.url),
                      formatDate(item.event_date),
                      item.duration_min ? `${item.duration_min} min` : null,
                      item.language,
                    ]
                      .filter(Boolean)
                      .join(' · ')}
                  </p>
                </div>
              </a>
            </li>
          ))}
        </ul>
      )}
    </DataCard>
  )
}
