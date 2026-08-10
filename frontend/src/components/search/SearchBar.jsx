import { useState } from 'react'
import { useTranslation } from 'react-i18next'

export default function SearchBar({ initialValue = '', onSubmit, size = 'md', autoFocus }) {
  const { t } = useTranslation()
  const [value, setValue] = useState(initialValue)

  const handleSubmit = (event) => {
    event.preventDefault()
    onSubmit(value.trim())
  }

  const sizes = {
    md: 'py-2.5 text-sm',
    lg: 'py-4 text-base',
  }

  return (
    <form onSubmit={handleSubmit} className="w-full" role="search">
      <div className="flex overflow-hidden rounded-xl border border-ink-200 bg-white shadow-sm focus-within:border-ink-400 focus-within:ring-2 focus-within:ring-ink-200">
        <input
          type="search"
          value={value}
          autoFocus={autoFocus}
          onChange={(event) => setValue(event.target.value)}
          placeholder={t('search.placeholder')}
          aria-label="Search for a neta by name or constituency"
          className={`min-w-0 flex-1 bg-transparent px-4 outline-none placeholder:text-ink-300 ${sizes[size]}`}
        />
        <button
          type="submit"
          className={`shrink-0 bg-ink-800 px-5 font-medium text-white transition hover:bg-ink-900 ${sizes[size]}`}
        >
          {t('search.button')}
        </button>
      </div>
    </form>
  )
}
