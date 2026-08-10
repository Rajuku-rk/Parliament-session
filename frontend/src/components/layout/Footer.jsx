import { Link } from 'react-router-dom'
import { GENERAL_DISCLAIMER } from '../../utils/constants'

const SOURCES = [
  { label: 'PRS India', href: 'https://prsindia.org' },
  { label: 'Sansad', href: 'https://sansad.in' },
  { label: 'MyNeta / ADR', href: 'https://myneta.info' },
  { label: 'ECI', href: 'https://eci.gov.in' },
  { label: 'MPLADS', href: 'https://mplads.gov.in' },
]

export default function Footer() {
  return (
    <footer className="mt-16 border-t border-ink-200 bg-white">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:grid-cols-3">
        <div>
          <p className="font-bold text-ink-900">
            Neta<span className="text-accent-600">Track</span>
          </p>
          <p className="mt-2 text-sm text-ink-400">
            Har neta ka report card — data se, public ke liye.
          </p>
        </div>

        <div>
          <p className="text-xs font-semibold tracking-wide text-ink-400 uppercase">Data sources</p>
          <ul className="mt-2 space-y-1 text-sm">
            {SOURCES.map((source) => (
              <li key={source.href}>
                <a
                  href={source.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-ink-600 hover:text-ink-900 hover:underline"
                >
                  {source.label}
                </a>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <p className="text-xs font-semibold tracking-wide text-ink-400 uppercase">Legal</p>
          <ul className="mt-2 space-y-1 text-sm">
            <li>
              <Link to="/privacy-policy" className="text-ink-600 hover:text-ink-900 hover:underline">
                Privacy Policy
              </Link>
            </li>
            <li>
              <Link to="/terms-of-use" className="text-ink-600 hover:text-ink-900 hover:underline">
                Terms of Use
              </Link>
            </li>
            <li>
              <Link to="/disclaimer" className="text-ink-600 hover:text-ink-900 hover:underline">
                Disclaimer
              </Link>
            </li>
            <li>
              <Link to="/grievance" className="text-ink-600 hover:text-ink-900 hover:underline">
                Grievance Officer
              </Link>
            </li>
          </ul>
        </div>
      </div>

      <div className="border-t border-ink-100 px-4 py-4">
        <p className="mx-auto max-w-6xl text-xs leading-relaxed text-ink-400">
          {GENERAL_DISCLAIMER} NetaTrack does not host any video or audio — all media entries link
          to the original publisher.
        </p>
      </div>
    </footer>
  )
}
