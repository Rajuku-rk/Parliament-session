import DataCard, { StatCard } from '../common/DataCard'
import Disclaimer from '../common/Disclaimer'
import { CRIMINAL_DISCLAIMER } from '../../utils/constants'
import { formatCrore, formatNumber, formatPercent } from '../../utils/formatters'

const NOT_TRACKED_NOTE =
  'PRS does not publish attendance or activity counts for this member.'

export default function OverviewTab({ neta }) {
  const untracked = neta.metrics_tracked === false

  return (
    <div className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Attendance"
          value={formatPercent(neta.attendance_percent)}
          sublabel="Of sittings during the term"
          notTracked={untracked}
          notTrackedNote={NOT_TRACKED_NOTE}
          sourceUrl={neta.source_prs_url}
          sourceName="PRS India"
        />
        <StatCard
          label="Questions asked"
          value={formatNumber(neta.questions_asked)}
          sublabel={`${formatNumber(neta.debates_participated)} debates joined`}
          notTracked={untracked}
          notTrackedNote={NOT_TRACKED_NOTE}
          sourceUrl={neta.source_prs_url}
          sourceName="PRS India"
        />
        <StatCard
          label="Declared cases"
          value={formatNumber(neta.criminal_cases)}
          sublabel="As stated in ECI affidavit"
          sourceUrl={neta.source_eci_url}
          sourceName="ECI affidavit"
        />
        <StatCard
          label="Declared assets"
          value={formatCrore(neta.total_assets_cr)}
          sublabel={`Liabilities ${formatCrore(neta.liabilities_cr)}`}
          sourceUrl={neta.source_myneta_url}
          sourceName="MyNeta"
        />
      </div>

      {neta.criminal_cases > 0 && <Disclaimer tone="warning">{CRIMINAL_DISCLAIMER}</Disclaimer>}

      <DataCard title="Legislative record" description="Counts across the current term">
        {untracked ? (
          <p className="py-2 text-sm text-ink-500">
            {NOT_TRACKED_NOTE} PRS withholds these counts for members holding certain offices —
            union ministers, the Speaker and the Leader of the Opposition. It does not mean the
            member was inactive.
          </p>
        ) : (
          <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {[
              ['Bills introduced', neta.bills_introduced],
              ['Bills passed', neta.bills_passed],
              ['Debates', neta.debates_participated],
              ['Questions', neta.questions_asked],
            ].map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-ink-400">{label}</dt>
                <dd className="text-xl font-semibold text-ink-900">{formatNumber(value)}</dd>
              </div>
            ))}
          </dl>
        )}
      </DataCard>

      {neta.data_period_note && (
        <p className="text-xs text-ink-400">{neta.data_period_note} (Source: PRS India)</p>
      )}

      {neta.bio && (
        <DataCard title="Background">
          <p className="text-sm leading-relaxed text-ink-700">{neta.bio}</p>
          {neta.profession && (
            <p className="mt-2 text-sm text-ink-500">Profession: {neta.profession}</p>
          )}
        </DataCard>
      )}
    </div>
  )
}
