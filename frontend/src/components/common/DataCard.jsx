import SourceBadge from './SourceBadge'

/** A single headline figure with its source attached.
 *
 * `notTracked` renders an explicit "not published" state. It exists because
 * PRS reports N/A for union ministers while showing a literal 0 alongside —
 * printing that 0 would state as fact that a minister asked no questions.
 */
export function StatCard({ label, value, sublabel, sourceUrl, sourceName, notTracked, notTrackedNote }) {
  return (
    <div className="rounded-xl border border-ink-200 bg-white p-4">
      <p className="text-xs font-medium tracking-wide text-ink-400 uppercase">{label}</p>
      {notTracked ? (
        <>
          <p className="mt-1 text-lg font-medium text-ink-300">Not published</p>
          <p className="mt-0.5 text-xs text-ink-400">
            {notTrackedNote || 'The source does not report this figure for this member.'}
          </p>
        </>
      ) : (
        <>
          <p className="mt-1 text-2xl font-semibold text-ink-900">{value}</p>
          {sublabel && <p className="mt-0.5 text-xs text-ink-400">{sublabel}</p>}
        </>
      )}
      <SourceBadge url={sourceUrl} name={sourceName} className="mt-2" />
    </div>
  )
}

/** Section wrapper used by every profile tab. */
export default function DataCard({ title, description, action, children }) {
  return (
    <section className="rounded-xl border border-ink-200 bg-white">
      {(title || action) && (
        <header className="flex items-start justify-between gap-4 border-b border-ink-100 px-4 py-3">
          <div>
            <h3 className="font-semibold text-ink-900">{title}</h3>
            {description && <p className="mt-0.5 text-xs text-ink-400">{description}</p>}
          </div>
          {action}
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  )
}

export function EmptyState({ children }) {
  return (
    <p className="py-6 text-center text-sm text-ink-400">
      {children || 'No records in our sources yet.'}
    </p>
  )
}
