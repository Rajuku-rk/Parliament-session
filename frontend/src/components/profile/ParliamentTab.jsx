import DataCard, { EmptyState } from '../common/DataCard'
import SourceBadge from '../common/SourceBadge'
import { Spinner, ErrorNote } from '../common/States'
import { useNetaSection } from '../../hooks/useNeta'
import { formatNumber, formatPercent } from '../../utils/formatters'

export default function ParliamentTab({ netaId }) {
  const { data, loading, error, retry } = useNetaSection(netaId, 'attendance')

  if (loading) return <Spinner />
  if (error) return <ErrorNote message={error} onRetry={retry} />

  const sessions = data || []

  return (
    <DataCard
      title="Session-wise attendance"
      description="Days present out of days the House sat"
      action={<SourceBadge url="https://prsindia.org" name="PRS India" />}
    >
      {sessions.length === 0 ? (
        <EmptyState>No session records in our sources yet.</EmptyState>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-left text-xs tracking-wide text-ink-400 uppercase">
                <th className="pb-2 font-medium">Session</th>
                <th className="pb-2 font-medium">Year</th>
                <th className="pb-2 text-right font-medium">Attended</th>
                <th className="pb-2 text-right font-medium">Rate</th>
                <th className="pb-2 text-right font-medium">Questions</th>
                <th className="pb-2 text-right font-medium">Debates</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((session) => {
                // PRS publishes a percentage per session and no day counts, so
                // its own figure wins. Deriving one from absent day counts
                // would invent precision the source never gave.
                const rate =
                  session.attendance_percent ??
                  (session.total_days ? (session.days_attended / session.total_days) * 100 : null)
                const hasDays = session.total_days != null && session.days_attended != null
                return (
                  <tr key={session.id} className="border-b border-ink-50 last:border-0">
                    <td className="py-2 text-ink-800">{session.session_name || '—'}</td>
                    <td className="py-2 text-ink-500">{session.year || '—'}</td>
                    <td className="py-2 text-right text-ink-800">
                      {hasDays
                        ? `${formatNumber(session.days_attended)} / ${formatNumber(session.total_days)}`
                        : '—'}
                    </td>
                    <td className="py-2 text-right font-medium text-ink-900">
                      {formatPercent(rate)}
                    </td>
                    <td className="py-2 text-right text-ink-500">
                      {formatNumber(session.questions_asked)}
                    </td>
                    <td className="py-2 text-right text-ink-500">{formatNumber(session.debates)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </DataCard>
  )
}
