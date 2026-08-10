import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

/** Null when auth is unconfigured, so the app still runs without login. */
export const supabase = url && anonKey ? createClient(url, anonKey) : null

export const authConfigured = Boolean(supabase)
