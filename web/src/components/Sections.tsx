import { useMemo } from 'react'
import { dateOnly, fmt, hm } from '../lib/day'
import type { Brief, Event, Part, SourceState, Task } from '../lib/hub'
import { renderMarkdown, safeUrl } from '../lib/markdown'

function Linked({ url, children }: { url: string | null; children: React.ReactNode }) {
  const href = safeUrl(url)
  return href ? <a href={href} target="_blank" rel="noopener noreferrer">{children}</a> : <>{children}</>
}

function Failed({ what, error }: { what: string; error: string }) {
  return <p className="bad">Couldn't load {what}: {error}</p>
}

export function Events({ part, today, now }: { part: Part<Event[]>; today: string; now: Date }) {
  if (part.error !== undefined) return <Failed what="the calendar" error={part.error} />
  if (!part.data.length) return <p className="empty">Nothing in the calendar today.</p>
  return (
    <ol>
      {part.data.map((e) => {
        const startsToday = fmt(e.starts_at, { year: 'numeric', month: '2-digit', day: '2-digit' }) ===
          fmt(dateOnly(today), { year: 'numeric', month: '2-digit', day: '2-digit' })
        const past = !e.all_day && e.ends_at !== null && new Date(e.ends_at) < now
        return (
          <li key={`${e.starts_at}-${e.title}`} className={`ev${past ? ' past' : ''}`}>
            <div className="t">
              {e.all_day ? 'All day' : startsToday ? hm(e.starts_at) : 'Cont.'}
              {!e.all_day && e.ends_at && e.ends_at !== e.starts_at && <small>to {hm(e.ends_at)}</small>}
            </div>
            <div className="what">
              <Linked url={e.url}>{e.title}</Linked>
              {e.location && <span>{e.location}</span>}
            </div>
          </li>
        )
      })}
    </ol>
  )
}

export function Tasks({ part, today }: { part: Part<Task[]>; today: string }) {
  if (part.error !== undefined) return <Failed what="tasks" error={part.error} />
  if (!part.data.length) return <p className="empty">Nothing due or overdue in Todoist.</p>
  return (
    <ul className="tasks">
      {part.data.map((t, i) => (
        <li key={`${t.url ?? t.title}-${i}`} className="task">
          <span><Linked url={t.url}>{t.title}</Linked></span>
          <span className="meta">
            {t.project && <><span>{t.project}</span> · </>}
            {t.due < today
              ? <span className="late">overdue, {fmt(dateOnly(t.due), { day: 'numeric', month: 'short' })}</span>
              : <span>today</span>}
          </span>
        </li>
      ))}
    </ul>
  )
}

export function BriefSection({ part, today }: { part: Part<Brief | null>; today: string }) {
  const html = useMemo(() => (part.data ? renderMarkdown(part.data.body) : ''), [part.data])
  if (part.error !== undefined) return <section><h2>The brief</h2><Failed what="the brief" error={part.error} /></section>
  const b = part.data
  if (!b) {
    return (
      <section>
        <h2>The brief</h2>
        <p className="empty">No brief in the Hub yet. It appears here once the daily brief job writes to the records inbox.</p>
      </section>
    )
  }
  const fromToday = fmt(b.produced_at, { year: 'numeric', month: '2-digit', day: '2-digit' }) ===
    fmt(dateOnly(today), { year: 'numeric', month: '2-digit', day: '2-digit' })
  return (
    <section>
      <h2>{b.title || 'The brief'}</h2>
      <p className={`note${fromToday ? '' : ' late'}`}>
        {fromToday
          ? `Written ${hm(b.produced_at)} by ${b.produced_by}.`
          : `No brief yet today. This is the latest, from ${fmt(b.produced_at, { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}.`}
      </p>
      {/* renderMarkdown sanitises: see lib/markdown.ts */}
      <div className="brief" dangerouslySetInnerHTML={{ __html: html }} />
    </section>
  )
}

const NAMES: Record<string, string> = { todoist: 'Todoist', calendar: 'Calendar', ctl: 'Records', inbox: 'Inbox' }
const when = (iso: string) => fmt(iso, { weekday: 'short', hour: '2-digit', minute: '2-digit' })

export function Freshness({ part, loadedAt }: { part: Part<SourceState[]>; loadedAt: Date }) {
  if (part.error !== undefined) return <footer className="fresh"><Failed what="ingest status" error={part.error} /></footer>
  return (
    <footer className="fresh">
      Read {hm(loadedAt.toISOString())}. Last ingest:
      <ul>
        {part.data.map((s) => (
          <li key={s.source}>
            {s.status === 'ok' || !s.finished_at
              ? `${NAMES[s.source] ?? s.source} ${s.finished_at ? when(s.finished_at) : ''}`
              : <><span className="bad">{NAMES[s.source] ?? s.source} failed</span>{s.last_ok ? `, last good ${when(s.last_ok)}` : ''}</>}
          </li>
        ))}
      </ul>
    </footer>
  )
}
