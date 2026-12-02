import { useState, type FormEvent } from 'react'
import { supabase } from '../lib/supabase'

/** Email, then the 6-digit code from the email (or its link). The code matters on a phone: a link
 * opens in the browser, but a home-screen app keeps its own storage, so the code signs in there. */
export function Login() {
  const [email, setEmail] = useState('')
  const [code, setCode] = useState('')
  const [sent, setSent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function send(e: FormEvent) {
    e.preventDefault()
    setBusy(true); setError(null)
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    })
    setBusy(false)
    if (error) setError(error.message)
    else setSent(true)
  }

  async function verify(e: FormEvent) {
    e.preventDefault()
    setBusy(true); setError(null)
    const { error } = await supabase.auth.verifyOtp({ email: email.trim(), token: code.trim(), type: 'email' })
    setBusy(false)
    if (error) setError(error.message)
  }

  return (
    <main className="login">
      <h1>Hub</h1>
      {!sent ? (
        <form onSubmit={send}>
          <label htmlFor="email">Email</label>
          <input id="email" type="email" autoComplete="email" required value={email}
            onChange={(e) => setEmail(e.target.value)} />
          <button type="submit" disabled={busy}>{busy ? 'Sending…' : 'Send sign-in email'}</button>
        </form>
      ) : (
        <form onSubmit={verify}>
          <p className="sub">Sent to {email}. Type the code from the email, or tap its link on this device.</p>
          <label htmlFor="code">Code</label>
          <input id="code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]*" required
            value={code} onChange={(e) => setCode(e.target.value)} />
          <button type="submit" disabled={busy}>{busy ? 'Checking…' : 'Sign in'}</button>
          <button type="button" className="quiet" onClick={() => { setSent(false); setCode('') }}>Use another email</button>
        </form>
      )}
      {error && <p className="bad" role="alert">{error}</p>}
    </main>
  )
}
