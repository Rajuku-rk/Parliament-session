import { HOUSES } from '../../utils/constants'
import { useFilterOptions } from '../../hooks/useNeta'

function Select({ label, value, options, onChange }) {
  return (
    <label className="flex flex-col gap-1">
      <span className="sr-only">{label}</span>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="rounded-lg border border-ink-200 bg-white px-3 py-2 text-sm text-ink-700 outline-none focus:border-ink-400 focus:ring-2 focus:ring-ink-200"
      >
        <option value="">{label}: any</option>
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  )
}

export default function FilterBar({ filters, onChange }) {
  const { states, parties } = useFilterOptions()

  const set = (key) => (value) => onChange({ ...filters, [key]: value })
  const hasFilters = filters.state || filters.party || filters.house

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select label="State" value={filters.state} options={states} onChange={set('state')} />
      <Select label="Party" value={filters.party} options={parties} onChange={set('party')} />
      <Select label="House" value={filters.house} options={HOUSES} onChange={set('house')} />
      {hasFilters && (
        <button
          type="button"
          onClick={() => onChange({ state: '', party: '', house: '' })}
          className="text-sm text-ink-400 underline-offset-2 hover:text-ink-700 hover:underline"
        >
          Clear
        </button>
      )}
    </div>
  )
}
