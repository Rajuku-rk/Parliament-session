import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <div className="mx-auto max-w-lg px-4 py-24 text-center">
      <p className="text-4xl font-bold text-ink-300">404</p>
      <h1 className="mt-2 text-xl font-semibold text-ink-900">This page does not exist</h1>
      <p className="mt-2 text-sm text-ink-500">
        The link may be out of date, or the representative may not be in our records yet.
      </p>
      <Link
        to="/"
        className="mt-6 inline-block rounded-lg bg-ink-800 px-4 py-2 text-sm font-medium text-white transition hover:bg-ink-900"
      >
        Back to search
      </Link>
    </div>
  )
}
