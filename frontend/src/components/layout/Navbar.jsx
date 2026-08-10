import { Link, NavLink } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../../hooks/useAuth'

function LanguageToggle() {
  const { i18n, t } = useTranslation()
  const next = i18n.language === 'hi' ? 'en' : 'hi'
  return (
    <button
      type="button"
      onClick={() => i18n.changeLanguage(next)}
      aria-label={`Switch to ${next === 'hi' ? 'Hindi' : 'English'}`}
      className="rounded-lg border border-white/20 px-2.5 py-1 text-sm font-medium text-ink-200 transition hover:text-white"
    >
      {t('nav.language')}
    </button>
  )
}

const linkClass = ({ isActive }) =>
  `text-sm font-medium transition ${isActive ? 'text-white' : 'text-ink-200 hover:text-white'}`

function AuthControl() {
  const { t } = useTranslation()
  const { user, loading, configured, signInWithGoogle, signOut } = useAuth()
  if (!configured || loading) return null

  if (!user) {
    return (
      <button
        type="button"
        onClick={signInWithGoogle}
        className="rounded-lg bg-white/10 px-3 py-1.5 text-sm font-medium text-white transition hover:bg-white/20"
      >
        {t('nav.signIn')}
      </button>
    )
  }

  return (
    <div className="flex items-center gap-2">
      <span className="hidden max-w-[16ch] truncate text-xs text-ink-300 sm:inline">
        {user.email}
      </span>
      <button
        type="button"
        onClick={signOut}
        className="rounded-lg bg-white/10 px-3 py-1.5 text-sm font-medium text-white transition hover:bg-white/20"
      >
        {t('nav.signOut')}
      </button>
    </div>
  )
}

export default function Navbar() {
  const { t } = useTranslation()

  return (
    <header className="sticky top-0 z-40 border-b border-ink-700 bg-ink-800">
      <nav className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
        <Link to="/" className="flex items-center gap-2">
          <span className="text-xl" aria-hidden="true">
            🏛️
          </span>
          <span className="text-lg font-bold text-white">
            Neta<span className="text-accent-500">Track</span>
          </span>
        </Link>

        <div className="flex items-center gap-5">
          <NavLink to="/search" className={linkClass}>
            {t('nav.search')}
          </NavLink>
          <NavLink to="/compare" className={linkClass}>
            {t('nav.compare')}
          </NavLink>
          <NavLink to="/about" className={linkClass}>
            {t('nav.about')}
          </NavLink>
          <LanguageToggle />
          <AuthControl />
        </div>
      </nav>
    </header>
  )
}
