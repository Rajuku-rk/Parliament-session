import { useEffect, useState } from 'react'
import DataCard from '../common/DataCard'
import Disclaimer from '../common/Disclaimer'
import SourceBadge from '../common/SourceBadge'
import { ErrorNote } from '../common/States'
import { useAuth } from '../../hooks/useAuth'
import { api } from '../../utils/api'

const SUGGESTIONS = [
  'What is their attendance record?',
  'What has been declared in their affidavit?',
  'How do their assets compare across elections?',
]

function SignInPrompt({ onGoogle, onEmail }) {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)
  const [error, setError] = useState(null)

  const submit = async (event) => {
    event.preventDefault()
    const { error: err } = await onEmail(email.trim())
    if (err) setError(err)
    else setSent(true)
  }

  if (sent) {
    return <p className="text-sm text-ink-600">Check your inbox for a sign-in link.</p>
  }

  return (
    <div className="space-y-3">
      <p className="text-sm text-ink-600">
        Sign in to ask questions about this representative. Everything else on this page stays
        open without an account.
      </p>
      <button
        type="button"
        onClick={onGoogle}
        className="rounded-lg bg-ink-800 px-4 py-2 text-sm font-medium text-white transition hover:bg-ink-900"
      >
        Continue with Google
      </button>
      <form onSubmit={submit} className="flex gap-2">
        <input
          type="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          placeholder="or your email address"
          className="min-w-0 flex-1 rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none focus:border-ink-400"
        />
        <button
          type="submit"
          className="rounded-lg border border-ink-300 px-3 py-2 text-sm font-medium text-ink-700 transition hover:bg-ink-100"
        >
          Send link
        </button>
      </form>
      {error && <p className="text-xs text-red-700">{error}</p>}
    </div>
  )
}

export default function AiChat({ neta }) {
  const { user, token, loading, configured, signInWithGoogle, signInWithEmail } = useAuth()
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [quota, setQuota] = useState(null)

  useEffect(() => {
    if (!token) return
    api
      .getAiQuota(token)
      .then(setQuota)
      .catch(() => setQuota(null))
  }, [token])

  const ask = async (text) => {
    const trimmed = text.trim()
    if (trimmed.length < 3 || busy) return

    setBusy(true)
    setError(null)
    setAnswer(null)
    try {
      const result = await api.askAi(neta.id, trimmed, token)
      setAnswer(result)
      setQuota({ queries_used: result.queries_used, queries_limit: result.queries_limit })
      setQuestion('')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (!configured) return null

  const remaining = quota ? Math.max(0, quota.queries_limit - quota.queries_used) : null
  const exhausted = remaining === 0

  return (
    <DataCard
      title="Ask about this record"
      description="Answers come only from the data on this page"
      action={
        remaining !== null && (
          <span className="shrink-0 rounded-full bg-ink-100 px-2 py-0.5 text-xs text-ink-600">
            {remaining} of {quota.queries_limit} left today
          </span>
        )
      }
    >
      {loading ? (
        <p className="text-sm text-ink-400">Checking your session…</p>
      ) : !user ? (
        <SignInPrompt onGoogle={signInWithGoogle} onEmail={signInWithEmail} />
      ) : (
        <>
          <form
            onSubmit={(event) => {
              event.preventDefault()
              ask(question)
            }}
            className="flex gap-2"
          >
            <input
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              maxLength={500}
              disabled={busy || exhausted}
              placeholder={
                exhausted ? 'Daily limit reached' : `Ask about ${neta.name}…`
              }
              className="min-w-0 flex-1 rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none focus:border-ink-400 disabled:bg-ink-50"
            />
            <button
              type="submit"
              disabled={busy || exhausted || question.trim().length < 3}
              className="shrink-0 rounded-lg bg-ink-800 px-4 py-2 text-sm font-medium text-white transition hover:bg-ink-900 disabled:opacity-40"
            >
              {busy ? 'Asking…' : 'Ask'}
            </button>
          </form>

          {!answer && !busy && !exhausted && (
            <div className="mt-3 flex flex-wrap gap-2">
              {SUGGESTIONS.map((text) => (
                <button
                  key={text}
                  type="button"
                  onClick={() => ask(text)}
                  className="rounded-full border border-ink-200 px-3 py-1 text-xs text-ink-600 transition hover:border-ink-400"
                >
                  {text}
                </button>
              ))}
            </div>
          )}

          {error && (
            <div className="mt-3">
              <ErrorNote message={error} />
            </div>
          )}

          {answer && (
            <div className="mt-4 space-y-3">
              <p className="text-sm leading-relaxed whitespace-pre-wrap text-ink-800">
                {answer.answer}
              </p>

              {answer.sources.length > 0 && (
                <div className="flex flex-wrap items-center gap-2">
                  {answer.sources.map((source) => (
                    <SourceBadge key={source.url} url={source.url} name={source.name} />
                  ))}
                </div>
              )}

              <Disclaimer>{answer.disclaimer}</Disclaimer>
            </div>
          )}
        </>
      )}
    </DataCard>
  )
}
