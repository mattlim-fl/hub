import { useCallback, useEffect, useState } from 'react'
import { dateOnly, fmt } from '../lib/day'
import { loadToday, type Today as TodayData } from '../lib/hub'
import { supabase } from '../lib/supabase'
import { BriefSection, Events, Freshness, Tasks } from './Sections'

const REFRESH_MS = 5 * 60 * 1000

export function Today() {
  const [data, setData] = useState<TodayData | null>(null)
  const [loadedAt, setLoadedAt] = useState(() => new Date())
  const [failed, setFailed] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setData(await loadToday(supabase))
      setLoadedAt(new Date())
      setFailed(null)
    } catch (e) {
      setFailed(e instanceof Error ? e.message : String(e))
    }
  }, [])

  // Load now, every 5 minutes while open, and whenever the app comes back to the front.
  useEffect(() => {
    void load()
    const timer = setInterval(() => { if (!document.hidden) void load() }, REFRESH_MS)
    const onShow = () => { if (!document.hidden) void load() }
    document.addEventListener('visibilitychange', onShow)
    return () => { clearInterval(timer); document.removeEventListener('visibilitychange', onShow) }
  }, [load])

  if (!data) {
    return <main><h1>Today</h1><p className="sub">{failed ? `Can't reach the Hub: ${failed}` : 'Reading the Hub…'}</p></main>
  }
  // There are always runs, so seeing none means this isn't Matt's account: the row rules name him alone.
  const noAccess = data.sources.data?.length === 0
  const evs = data.events.data?.length
  const due = data.tasks.data?.length
  const count = (n: number | undefined, one: string, many: string, tail = '') =>
    n === undefined ? `${many} unavailable` : `${n} ${n === 1 ? one : many}${tail}`
  return (
    <main>
      <header>
        <h1>{fmt(dateOnly(data.today), { weekday: 'long', day: 'numeric', month: 'long' })}</h1>
        <p className="sub">
          {noAccess ? 'This account has no access to the Hub.' :
            `${count(evs, 'event', 'events')} · ${count(due, 'task', 'tasks', ' due')}`}
          {failed && ' · refresh failed, showing the last read'}
        </p>
      </header>
      {!noAccess && (
        <>
          <section><h2>The day</h2><Events part={data.events} today={data.today} now={data.now} /></section>
          <section><h2>Due</h2><Tasks part={data.tasks} today={data.today} /></section>
          <BriefSection part={data.brief} today={data.today} />
          <Freshness part={data.sources} loadedAt={loadedAt} />
        </>
      )}
      <button type="button" className="quiet signout" onClick={() => void supabase.auth.signOut()}>Sign out</button>
    </main>
  )
}
