import { useCallback, useEffect, useState } from 'react'

/**
 * Runs an async function and tracks loading/error/data.
 * `deps` behaves like a useEffect dependency list.
 */
export function useAsync(fn, deps = [], { skip = false } = {}) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(!skip)
  const [nonce, setNonce] = useState(0)

  const retry = useCallback(() => setNonce((n) => n + 1), [])

  useEffect(() => {
    if (skip) {
      setLoading(false)
      return
    }

    // Guards against a slow earlier request resolving after a newer one.
    let active = true
    setLoading(true)
    setError(null)

    fn()
      .then((result) => active && setData(result))
      .catch((err) => active && setError(err.message))
      .finally(() => active && setLoading(false))

    return () => {
      active = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, nonce, skip])

  return { data, error, loading, retry }
}
