import { sourceHost } from '../../utils/formatters'

/**
 * Rule #1: no data point appears without its source. Render this next to
 * every figure. When there is no URL it says so plainly rather than
 * silently implying the number is verified.
 */
export default function SourceBadge({ url, name, className = '' }) {
  const host = sourceHost(url)
  const label = name || host

  if (!url) {
    return (
      <span
        className={`inline-flex items-center gap-1 rounded-full bg-ink-100 px-2 py-0.5 text-xs text-ink-400 ${className}`}
      >
        Source not recorded
      </span>
    )
  }

  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className={`inline-flex items-center gap-1 rounded-full bg-ink-100 px-2 py-0.5 text-xs text-ink-600 transition hover:bg-ink-200 ${className}`}
    >
      <svg viewBox="0 0 24 24" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6M15 3h6v6M10 14 21 3" />
      </svg>
      Source: {label || 'official record'}
    </a>
  )
}
