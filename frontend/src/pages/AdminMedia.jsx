import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import DataCard from '../components/common/DataCard'
import Disclaimer from '../components/common/Disclaimer'
import { ErrorNote, Spinner } from '../components/common/States'
import { useAuth } from '../hooks/useAuth'
import { useDocumentMeta } from '../hooks/useDocumentMeta'
import { api } from '../utils/api'
import { MEDIA_TYPE_LABELS } from '../utils/constants'
import { formatDate } from '../utils/formatters'

const BLANK = {
  type: 'rally',
  title: '',
  url: '',
  source_name: '',
  source_channel: '',
  event_date: '',
  duration_min: '',
  language: 'Hindi',
}

export default function AdminMedia() {
  const { user, token, loading: authLoading } = useAuth()
  const [curator, setCurator] = useState(null)
  const [checking, setChecking] = useState(true)

  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [neta, setNeta] = useState(null)
  const [links, setLinks] = useState([])
  const [form, setForm] = useState(BLANK)
  const [error, setError] = useState(null)
  const [saving, setSaving] = useState(false)

  useDocumentMeta({ title: 'Curator — media links', noIndex: true })

  useEffect(() => {
    if (!token) {
      setChecking(false)
      return
    }
    api
      .adminWhoami(token)
      .then(setCurator)
      .catch(() => setCurator(null))
      .finally(() => setChecking(false))
  }, [token])

  const search = async (event) => {
    event.preventDefault()
    if (query.trim().length < 2) return
    const data = await api.searchNetas({ q: query.trim(), limit: 8 })
    setResults(data.items)
  }

  const pick = async (item) => {
    setNeta(item)
    setResults([])
    setError(null)
    try {
      setLinks(await api.adminListMedia(item.id, token))
    } catch (err) {
      setError(err.message)
    }
  }

  const submit = async (event) => {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      const payload = {
        ...form,
        neta_id: neta.id,
        event_date: form.event_date || null,
        duration_min: form.duration_min ? Number(form.duration_min) : null,
        source_channel: form.source_channel || null,
      }
      const created = await api.adminAddMedia(payload, token)
      setLinks([created, ...links])
      setForm(BLANK)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const remove = async (id) => {
    try {
      await api.adminDeleteMedia(id, token)
      setLinks(links.filter((l) => l.id !== id))
    } catch (err) {
      setError(err.message)
    }
  }

  if (authLoading || checking) return <Spinner className="py-24" />

  if (!user || !curator) {
    return (
      <div className="mx-auto max-w-lg px-4 py-20 text-center">
        <h1 className="text-xl font-semibold text-ink-900">Curator area</h1>
        <p className="mt-2 text-sm text-ink-500">
          {user
            ? 'Your account is not on the curator list.'
            : 'Sign in with a curator account to add media links.'}
        </p>
        <Link to="/" className="mt-6 inline-block text-sm text-ink-600 underline">
          Back to NetaTrack
        </Link>
      </div>
    )
  }

  const field = (key) => ({
    value: form[key],
    onChange: (event) => setForm({ ...form, [key]: event.target.value }),
    className:
      'w-full rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none focus:border-ink-400',
  })

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-2xl font-bold text-ink-900">Media links</h1>
      <p className="mt-1 text-sm text-ink-500">Signed in as {curator.email}</p>

      <Disclaimer className="mt-4">
        NetaTrack links to media, it never hosts it. Paste the URL of the original publisher&apos;s
        page — the platform stores the link and nothing else.
      </Disclaimer>

      <div className="mt-6">
        <form onSubmit={search} className="flex gap-2">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Find a representative…"
            className="min-w-0 flex-1 rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none focus:border-ink-400"
          />
          <button
            type="submit"
            className="rounded-lg bg-ink-800 px-4 py-2 text-sm font-medium text-white hover:bg-ink-900"
          >
            Search
          </button>
        </form>

        {results.length > 0 && (
          <ul className="mt-2 rounded-lg border border-ink-200 bg-white">
            {results.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => pick(item)}
                  className="w-full px-3 py-2 text-left text-sm hover:bg-ink-50"
                >
                  {item.name}
                  <span className="text-ink-400">
                    {' '}
                    — {[item.party, item.constituency].filter(Boolean).join(', ')}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {error && (
        <div className="mt-4">
          <ErrorNote message={error} />
        </div>
      )}

      {neta && (
        <div className="mt-6 space-y-4">
          <DataCard title={`Add a link for ${neta.name}`}>
            <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
              <label className="sm:col-span-2">
                <span className="text-xs text-ink-400">Title</span>
                <input required {...field('title')} />
              </label>
              <label className="sm:col-span-2">
                <span className="text-xs text-ink-400">URL (original publisher)</span>
                <input required type="url" placeholder="https://…" {...field('url')} />
              </label>
              <label>
                <span className="text-xs text-ink-400">Type</span>
                <select {...field('type')}>
                  {Object.entries(MEDIA_TYPE_LABELS).map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span className="text-xs text-ink-400">Publisher</span>
                <input required placeholder="e.g. Sansad TV" {...field('source_name')} />
              </label>
              <label>
                <span className="text-xs text-ink-400">Channel (optional)</span>
                <input {...field('source_channel')} />
              </label>
              <label>
                <span className="text-xs text-ink-400">Date</span>
                <input type="date" {...field('event_date')} />
              </label>
              <label>
                <span className="text-xs text-ink-400">Duration (min)</span>
                <input type="number" min="0" {...field('duration_min')} />
              </label>
              <label>
                <span className="text-xs text-ink-400">Language</span>
                <input {...field('language')} />
              </label>
              <div className="sm:col-span-2">
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-ink-800 px-4 py-2 text-sm font-medium text-white hover:bg-ink-900 disabled:opacity-50"
                >
                  {saving ? 'Saving…' : 'Add link'}
                </button>
              </div>
            </form>
          </DataCard>

          <DataCard title={`Existing links (${links.length})`}>
            {links.length === 0 ? (
              <p className="py-4 text-center text-sm text-ink-400">Nothing added yet.</p>
            ) : (
              <ul className="divide-y divide-ink-100">
                {links.map((link) => (
                  <li key={link.id} className="flex items-start justify-between gap-3 py-2">
                    <div className="min-w-0">
                      <a
                        href={link.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-sm text-ink-800 hover:underline"
                      >
                        {link.title}
                      </a>
                      <p className="text-xs text-ink-400">
                        {[
                          MEDIA_TYPE_LABELS[link.type],
                          link.source_name,
                          formatDate(link.event_date),
                        ]
                          .filter(Boolean)
                          .join(' · ')}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => remove(link.id)}
                      className="shrink-0 text-xs text-red-700 hover:underline"
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </DataCard>
        </div>
      )}
    </div>
  )
}
