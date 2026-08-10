import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import DataCard from '../common/DataCard'
import { ErrorNote } from '../common/States'
import { useAuth } from '../../hooks/useAuth'
import { api } from '../../utils/api'

const FIELDS = [
  ['score_attendance', 'attendance'],
  ['score_parliament', 'parliament'],
  ['score_local_dev', 'localDev'],
  ['score_promises', 'promises'],
  ['score_background', 'background'],
]

function Stars({ value, onChange, label }) {
  return (
    <div className="flex items-center justify-between gap-4 py-1.5">
      <span className="text-sm text-ink-700">{label}</span>
      <div className="flex gap-1" role="radiogroup" aria-label={label}>
        {[1, 2, 3, 4, 5].map((n) => (
          <button
            key={n}
            type="button"
            role="radio"
            aria-checked={value === n}
            aria-label={`${n}`}
            onClick={() => onChange(value === n ? null : n)}
            className={`h-7 w-7 rounded-md border text-sm transition ${
              value >= n
                ? 'border-accent-500 bg-accent-100 text-accent-600'
                : 'border-ink-200 text-ink-300 hover:border-ink-400'
            }`}
          >
            ★
          </button>
        ))}
      </div>
    </div>
  )
}

export default function Scorecard({ netaId }) {
  const { t } = useTranslation()
  const { user, token, configured } = useAuth()
  const [scores, setScores] = useState({})
  const [notes, setNotes] = useState('')
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!token || !netaId) return
    api
      .getScorecard(netaId, token)
      .then((data) => {
        if (!data) return
        setScores(Object.fromEntries(FIELDS.map(([key]) => [key, data[key] ?? null])))
        setNotes(data.personal_notes || '')
      })
      .catch(() => {})
  }, [token, netaId])

  const save = async () => {
    setStatus('saving')
    setError(null)
    try {
      await api.saveScorecard({ neta_id: netaId, ...scores, personal_notes: notes || null }, token)
      setStatus('saved')
      setTimeout(() => setStatus('idle'), 2500)
    } catch (err) {
      setError(err.message)
      setStatus('idle')
    }
  }

  const remove = async () => {
    await api.deleteScorecard(netaId, token).catch(() => {})
    setScores({})
    setNotes('')
    setStatus('idle')
  }

  if (!configured) return null

  return (
    <DataCard title={t('scorecard.title')} description={t('scorecard.subtitle')}>
      {!user ? (
        <p className="text-sm text-ink-500">{t('scorecard.signIn')}</p>
      ) : (
        <>
          <div className="divide-y divide-ink-100">
            {FIELDS.map(([key, labelKey]) => (
              <Stars
                key={key}
                label={t(`scorecard.${labelKey}`)}
                value={scores[key] ?? null}
                onChange={(value) => setScores((prev) => ({ ...prev, [key]: value }))}
              />
            ))}
          </div>

          <label className="mt-4 block">
            <span className="text-xs text-ink-400">{t('scorecard.notes')}</span>
            <textarea
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              maxLength={2000}
              rows={3}
              placeholder={t('scorecard.notesPlaceholder')}
              className="mt-1 w-full rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none focus:border-ink-400"
            />
          </label>

          {error && (
            <div className="mt-3">
              <ErrorNote message={error} />
            </div>
          )}

          <div className="mt-3 flex items-center gap-3">
            <button
              type="button"
              onClick={save}
              disabled={status === 'saving'}
              className="rounded-lg bg-ink-800 px-4 py-2 text-sm font-medium text-white transition hover:bg-ink-900 disabled:opacity-50"
            >
              {status === 'saving' ? t('scorecard.saving') : t('scorecard.save')}
            </button>
            {status === 'saved' && (
              <span className="text-sm text-green-700">{t('scorecard.saved')}</span>
            )}
            <button
              type="button"
              onClick={remove}
              className="ml-auto text-xs text-ink-400 underline-offset-2 hover:text-ink-700 hover:underline"
            >
              {t('scorecard.clear')}
            </button>
          </div>
        </>
      )}
    </DataCard>
  )
}
