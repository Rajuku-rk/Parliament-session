import { useCallback, useEffect, useState } from 'react'
import { supabase, authConfigured } from '../lib/supabase'

/**
 * Session state plus the helpers the UI needs.
 *
 * Reads the current session on mount and then follows auth changes, so a token
 * refresh or a sign-out in another tab is reflected here without a reload.
 */
export function useAuth() {
  const [session, setSession] = useState(null)
  const [loading, setLoading] = useState(authConfigured)

  useEffect(() => {
    if (!supabase) return

    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session)
      setLoading(false)
    })

    const { data: sub } = supabase.auth.onAuthStateChange((_event, next) => setSession(next))
    return () => sub.subscription.unsubscribe()
  }, [])

  const signInWithGoogle = useCallback(async () => {
    if (!supabase) return
    await supabase.auth.signInWithOAuth({
      provider: 'google',
      options: { redirectTo: window.location.href },
    })
  }, [])

  const signInWithEmail = useCallback(async (email) => {
    if (!supabase) return { error: 'Auth is not configured.' }
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.href },
    })
    return { error: error?.message || null }
  }, [])

  const signOut = useCallback(async () => {
    if (supabase) await supabase.auth.signOut()
  }, [])

  return {
    session,
    user: session?.user || null,
    token: session?.access_token || null,
    loading,
    configured: authConfigured,
    signInWithGoogle,
    signInWithEmail,
    signOut,
  }
}
