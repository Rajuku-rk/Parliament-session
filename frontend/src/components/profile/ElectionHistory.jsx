import DataCard, { EmptyState } from '../common/DataCard'
import SourceBadge from '../common/SourceBadge'
import { Spinner, ErrorNote } from '../common/States'
import { useNetaSection } from '../../hooks/useNeta'
import { formatNumber, formatPercent } from '../../utils/formatters'

export default function ElectionHistory({ netaId }) {
  const { data, loading, error, retry } = useNetaSection(netaId, 'elections')

  if (loading) return <Spinner />
  if (error) return <ErrorNote message={error} onRetry={retry} />

  const results = data || []

  return (
    <DataCard title="Election history" description="Contests on the Election Commission record">
      {results.length === 0 ? (
        <EmptyState>No election records in our sources yet.</EmptyState>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[600px] text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-left text-xs tracking-wide text-ink-400 uppercase">
                <th className="pb-2 font-medium">Year</th>
                <th className="pb-2 font-medium">Contest</th>
                <th className="pb-2 font-medium">Party</th>
                <th className="pb-2 text-right font-medium">Votes</th>
                <th className="pb-2 text-right font-medium">Share</th>
                <th className="pb-2 font-medium">Result</th>
                <th className="pb-2 font-medium">Source</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {results.map((row) => (
                <tr key={row.id} className="border-b border-ink-50 last:border-0">
                  <td className="py-2 text-ink-800">{row.election_year || '—'}</td>
                  <td className="py-2 text-ink-600">
                    {[row.constituency, row.election_type].filter(Boolean).join(' · ') || '—'}
                  </td>
                  <td className="py-2 text-ink-600">{row.party || '—'}</td>
                  <td className="py-2 text-right text-ink-600">
                    {formatNumber(row.votes_received)}
                  </td>
                  <td className="py-2 text-right text-ink-600">
                    {formatPercent(row.vote_percent)}
                  </td>
                  <td className="py-2">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                        row.result === 'won'
                          ? 'bg-green-100 text-green-800'
                          : 'bg-ink-100 text-ink-600'
                      }`}
                    >
                      {row.result === 'won' ? 'Won' : row.result === 'lost' ? 'Lost' : '—'}
                    </span>
                  </td>
                  <td className="py-2">
                    <SourceBadge url={row.source_url} name="ECI" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </DataCard>
  )
}
