import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import DataCard, { EmptyState } from '../common/DataCard'
import SourceBadge from '../common/SourceBadge'
import { Spinner, ErrorNote } from '../common/States'
import { useNetaSection } from '../../hooks/useNeta'
import { formatCrore, formatNumber } from '../../utils/formatters'

// Categorical slots 1–3 of the validated palette. Fixed order, never cycled.
// Validated against the white card surface: worst adjacent CVD ΔE 9.2,
// normal-vision ΔE 27.6. Aqua sits at 2.82:1 contrast, so the relief rule
// applies — the table view below the chart is that relief, and is not optional.
const SERIES = [
  { key: 'allocated_cr', name: 'Allocated', color: '#2a78d6' },
  { key: 'released_cr', name: 'Released', color: '#eb6834' },
  { key: 'utilized_cr', name: 'Utilised', color: '#1baf7a' },
]

const AXIS = '#898781'
const GRID = '#e1e0d9'

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-lg border border-ink-200 bg-white px-3 py-2 text-xs shadow-md">
      <p className="mb-1 font-semibold text-ink-900">{label}</p>
      {payload.map((entry) => (
        <p key={entry.dataKey} className="flex items-center gap-2 text-ink-600">
          <span
            aria-hidden="true"
            className="inline-block h-2 w-2 rounded-full"
            style={{ backgroundColor: entry.color }}
          />
          {entry.name}
          <strong className="ml-auto tabular-nums text-ink-900">{formatCrore(entry.value)}</strong>
        </p>
      ))}
    </div>
  )
}

export default function MpladsTab({ netaId }) {
  const { data, loading, error, retry } = useNetaSection(netaId, 'mplads')

  if (loading) return <Spinner />
  if (error) return <ErrorNote message={error} onRetry={retry} />

  const rows = data || []

  if (rows.length === 0) {
    return (
      <DataCard title="MPLADS constituency funds">
        <EmptyState>No MPLADS records in our sources for this representative.</EmptyState>
      </DataCard>
    )
  }

  const chartData = rows.map((row) => ({
    ...row,
    allocated_cr: Number(row.allocated_cr) || 0,
    released_cr: Number(row.released_cr) || 0,
    utilized_cr: Number(row.utilized_cr) || 0,
  }))

  return (
    <DataCard
      title="MPLADS constituency funds"
      description="Allocated, released and utilised, in ₹ crore per financial year"
      action={<SourceBadge url="https://mplads.gov.in" name="mplads.gov.in" />}
    >
      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 8, right: 8, bottom: 0, left: -8 }} barGap={2}>
            <CartesianGrid stroke={GRID} strokeWidth={1} vertical={false} />
            <XAxis
              dataKey="financial_year"
              tick={{ fill: AXIS, fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: GRID }}
            />
            <YAxis
              tick={{ fill: AXIS, fontSize: 12 }}
              tickLine={false}
              axisLine={false}
              width={44}
              tickFormatter={(value) => `₹${value}`}
            />
            <Tooltip content={<ChartTooltip />} cursor={{ fill: 'rgba(11,11,11,0.04)' }} />
            <Legend
              iconType="circle"
              iconSize={8}
              wrapperStyle={{ fontSize: 12, color: '#52514e', paddingTop: 8 }}
            />
            {SERIES.map((series) => (
              <Bar
                key={series.key}
                dataKey={series.key}
                name={series.name}
                fill={series.color}
                maxBarSize={24}
                radius={[4, 4, 0, 0]}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Table view — the accessible route to every value, and the required
          relief for the aqua series' sub-3:1 contrast. */}
      <div className="mt-6 overflow-x-auto">
        <table className="w-full min-w-[560px] text-sm">
          <caption className="sr-only">
            MPLADS funds by financial year, in rupees crore
          </caption>
          <thead>
            <tr className="border-b border-ink-100 text-left text-xs tracking-wide text-ink-400 uppercase">
              <th className="pb-2 font-medium">Financial year</th>
              <th className="pb-2 text-right font-medium">Allocated</th>
              <th className="pb-2 text-right font-medium">Released</th>
              <th className="pb-2 text-right font-medium">Utilised</th>
              <th className="pb-2 text-right font-medium">Projects done</th>
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {rows.map((row) => (
              <tr key={row.id} className="border-b border-ink-50 last:border-0">
                <td className="py-2 text-ink-800 tabular-nums">{row.financial_year || '—'}</td>
                <td className="py-2 text-right text-ink-600">{formatCrore(row.allocated_cr)}</td>
                <td className="py-2 text-right text-ink-600">{formatCrore(row.released_cr)}</td>
                <td className="py-2 text-right font-medium text-ink-900">
                  {formatCrore(row.utilized_cr)}
                </td>
                <td className="py-2 text-right text-ink-600">
                  {formatNumber(row.projects_completed)} / {formatNumber(row.projects_sanctioned)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </DataCard>
  )
}
