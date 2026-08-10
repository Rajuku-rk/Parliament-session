/**
 * Reusable disclaimer box. `tone="warning"` is used for the criminal-record
 * section, where the plan requires the notice to be permanently visible.
 */
export default function Disclaimer({ children, tone = 'neutral', className = '' }) {
  const tones = {
    neutral: 'border-ink-200 bg-ink-100/60 text-ink-600',
    warning: 'border-amber-300 bg-amber-50 text-amber-900',
  }

  return (
    <div
      className={`flex gap-2 rounded-lg border px-3 py-2.5 text-xs leading-relaxed ${tones[tone]} ${className}`}
    >
      <span aria-hidden="true">{tone === 'warning' ? '⚠️' : 'ℹ️'}</span>
      <p>{children}</p>
    </div>
  )
}
