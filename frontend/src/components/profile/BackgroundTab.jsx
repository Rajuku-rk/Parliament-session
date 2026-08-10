import DataCard, { EmptyState } from '../common/DataCard'
import Disclaimer from '../common/Disclaimer'
import SourceBadge from '../common/SourceBadge'
import { Spinner, ErrorNote } from '../common/States'
import { useNetaSection } from '../../hooks/useNeta'
import { CRIMINAL_DISCLAIMER } from '../../utils/constants'
import { formatCrore } from '../../utils/formatters'

function CriminalCases({ netaId }) {
  const { data, loading, error, retry } = useNetaSection(netaId, 'criminal')

  if (loading) return <Spinner />
  if (error) return <ErrorNote message={error} onRetry={retry} />

  const cases = data || []

  return (
    <DataCard
      title="Cases declared in election affidavit"
      description="Self-declared by the candidate to the Election Commission"
    >
      {/* The plan requires this notice to stay visible whether or not
          any cases exist, so a clean record is not read as a verdict either. */}
      <Disclaimer tone="warning" className="mb-4">
        {CRIMINAL_DISCLAIMER}
      </Disclaimer>

      {cases.length === 0 ? (
        <EmptyState>No cases were declared in the affidavits we have on record.</EmptyState>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-left text-xs tracking-wide text-ink-400 uppercase">
                <th className="pb-2 font-medium">Year</th>
                <th className="pb-2 font-medium">Sections declared</th>
                <th className="pb-2 font-medium">Court</th>
                <th className="pb-2 font-medium">Status on record</th>
                <th className="pb-2 font-medium">Source</th>
              </tr>
            </thead>
            <tbody>
              {cases.map((item) => (
                <tr key={item.id} className="border-b border-ink-50 last:border-0">
                  <td className="py-2 text-ink-500">{item.year || '—'}</td>
                  <td className="py-2 text-ink-800">{item.section || '—'}</td>
                  <td className="py-2 text-ink-600">{item.court || '—'}</td>
                  <td className="py-2 text-ink-800">{item.status || 'Not stated'}</td>
                  <td className="py-2">
                    <SourceBadge url={item.source_url} name={item.source_name} />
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

function Assets({ netaId }) {
  const { data, loading, error, retry } = useNetaSection(netaId, 'assets')

  if (loading) return <Spinner />
  if (error) return <ErrorNote message={error} onRetry={retry} />

  const declarations = data || []

  return (
    <DataCard title="Declared assets by election" description="From ECI affidavits">
      {declarations.length === 0 ? (
        <EmptyState>No asset declarations in our sources yet.</EmptyState>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-sm">
            <thead>
              <tr className="border-b border-ink-100 text-left text-xs tracking-wide text-ink-400 uppercase">
                <th className="pb-2 font-medium">Election</th>
                <th className="pb-2 text-right font-medium">Movable</th>
                <th className="pb-2 text-right font-medium">Immovable</th>
                <th className="pb-2 text-right font-medium">Liabilities</th>
                <th className="pb-2 text-right font-medium">Total</th>
                <th className="pb-2 font-medium">Source</th>
              </tr>
            </thead>
            <tbody>
              {declarations.map((item) => (
                <tr key={item.id} className="border-b border-ink-50 last:border-0">
                  <td className="py-2 text-ink-800">{item.election_year || '—'}</td>
                  <td className="py-2 text-right text-ink-600">{formatCrore(item.movable_cr)}</td>
                  <td className="py-2 text-right text-ink-600">{formatCrore(item.immovable_cr)}</td>
                  <td className="py-2 text-right text-ink-600">
                    {formatCrore(item.liabilities_cr)}
                  </td>
                  <td className="py-2 text-right font-medium text-ink-900">
                    {formatCrore(item.total_cr)}
                  </td>
                  <td className="py-2">
                    <SourceBadge url={item.source_url} name="Affidavit" />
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

export default function BackgroundTab({ netaId }) {
  return (
    <div className="space-y-4">
      <CriminalCases netaId={netaId} />
      <Assets netaId={netaId} />
    </div>
  )
}
