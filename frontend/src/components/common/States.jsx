export function Spinner({ className = '' }) {
  return (
    <div className={`flex justify-center py-10 ${className}`} role="status" aria-live="polite">
      <div className="h-6 w-6 animate-spin rounded-full border-2 border-ink-200 border-t-ink-600" />
      <span className="sr-only">Loading</span>
    </div>
  )
}

export function ErrorNote({ message, onRetry }) {
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
      <p>{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-2 rounded-md border border-red-300 px-2 py-1 text-xs font-medium transition hover:bg-red-100"
        >
          Try again
        </button>
      )}
    </div>
  )
}
