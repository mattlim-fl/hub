import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL as string | undefined
const key = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined

/** True when the build was given the project URL and publishable key. */
export const configured = Boolean(url && key)

// The publishable key only identifies the project: every read still needs Matt's login, and the
// database's row rules name his user alone. The session is kept in this browser's storage and its
// tokens are refreshed in the background, so a login lasts until he signs out.
export const supabase = createClient(url ?? 'http://localhost', key ?? 'missing', {
  auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true, flowType: 'implicit' },
})
