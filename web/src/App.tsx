import { useEffect, useState } from 'react'
import type { Session } from '@supabase/supabase-js'
import { Login } from './components/Login'
import { Today } from './components/Today'
import { configured, supabase } from './lib/supabase'

export default function App() {
  const [session, setSession] = useState<Session | null | undefined>(undefined)

  useEffect(() => {
    void supabase.auth.getSession().then(({ data }) => setSession(data.session))
    const { data } = supabase.auth.onAuthStateChange((_event, s) => setSession(s))
    return () => data.subscription.unsubscribe()
  }, [])

  if (!configured) return <main><h1>Hub</h1><p className="bad">This build has no Supabase settings (VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY).</p></main>
  if (session === undefined) return <main><p className="sub">Loading…</p></main>
  return session ? <Today /> : <Login />
}
