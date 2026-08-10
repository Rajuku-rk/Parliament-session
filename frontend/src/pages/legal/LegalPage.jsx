export default function LegalPage({ title, updated, children }) {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <h1 className="text-2xl font-bold text-ink-900">{title}</h1>
      {updated && <p className="mt-1 text-xs text-ink-400">Last updated: {updated}</p>}
      <div className="mt-6 space-y-4 text-sm leading-relaxed text-ink-700 [&_h2]:mt-6 [&_h2]:font-semibold [&_h2]:text-ink-900 [&_li]:ml-5 [&_li]:list-disc">
        {children}
      </div>
    </div>
  )
}

/** Marks copy that a lawyer still has to sign off on before launch. */
export function NeedsReview() {
  return (
    <div className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2.5 text-xs text-amber-900">
      ⚠️ Draft copy. This page must be reviewed by a qualified advocate and the placeholder
      details filled in before NetaTrack goes live.
    </div>
  )
}
