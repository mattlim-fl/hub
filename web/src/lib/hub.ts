import type { SupabaseClient } from '@supabase/supabase-js'
import { todayBounds } from './day'

export type Event = { title: string; starts_at: string; ends_at: string | null; url: string | null; all_day: boolean; location: string }
export type Task = { title: string; due: string; project: string | null; url: string | null; priority: number }
export type Brief = { id: string; title: string; body: string; produced_by: string; produced_at: string }
export type RunRow = { source: string; status: string; finished_at: string | null }
export type SourceState = { source: string; status: string; finished_at: string | null; last_ok: string | null }

/** Each part loads on its own: one failing doesn't blank the others. */
export type Part<T> = { data: T; error?: undefined } | { data?: undefined; error: string }

export type Today = {
  today: string
  now: Date
  events: Part<Event[]>
  tasks: Part<Task[]>
  brief: Part<Brief | null>
  sources: Part<SourceState[]>
}

const errorOf = (e: { message: string } | null) => (e ? e.message : undefined)

/** The newest finished run per source, and its last good finish. Rows come newest first. */
export function sourceStates(rows: RunRow[]): SourceState[] {
  const out = new Map<string, SourceState>()
  for (const r of rows) {
    if (r.status === 'running') continue
    const s = out.get(r.source) ?? { source: r.source, status: r.status, finished_at: r.finished_at, last_ok: null }
    if (!s.last_ok && r.status === 'ok') s.last_ok = r.finished_at
    out.set(r.source, s)
  }
  return [...out.values()].sort((a, b) => a.source.localeCompare(b.source))
}

/** Open tasks due today or earlier: overdue first (oldest first), then by Todoist priority (4 is highest). */
export function orderTasks(tasks: Task[]): Task[] {
  return [...tasks].sort((a, b) => a.due.localeCompare(b.due) || b.priority - a.priority)
}

export async function loadToday(db: SupabaseClient, now = new Date()): Promise<Today> {
  const { today, start, end } = todayBounds(now)
  const [ev, tk, br, rn] = await Promise.all([
    db.from('current_items').select('title, starts_at, ends_at, url, extra')
      .eq('kind', 'event').lt('starts_at', end.toISOString()).gt('ends_at', start.toISOString())
      .order('starts_at'),
    db.from('current_items').select('title, due, project, url, extra')
      .eq('kind', 'task').eq('status', 'open').lte('due', today),
    db.from('outputs').select('id, title, body, produced_by, produced_at')
      .eq('kind', 'brief').lte('produced_at', now.toISOString())
      .order('produced_at', { ascending: false }).limit(1),
    db.from('runs').select('source, status, finished_at').order('id', { ascending: false }).limit(300),
  ])
  type WithExtra = { extra: Record<string, unknown> | null }
  return {
    today,
    now,
    events: ev.error ? { error: errorOf(ev.error)! } : {
      data: (ev.data as (Omit<Event, 'all_day' | 'location'> & WithExtra)[]).map(({ extra, ...e }) => ({
        ...e, all_day: extra?.all_day === true, location: String(extra?.location ?? ''),
      })),
    },
    tasks: tk.error ? { error: errorOf(tk.error)! } : {
      data: orderTasks((tk.data as (Omit<Task, 'priority'> & WithExtra)[]).map(({ extra, ...t }) => ({
        ...t, priority: Number(extra?.priority ?? 1),
      }))),
    },
    brief: br.error ? { error: errorOf(br.error)! } : { data: (br.data?.[0] as Brief | undefined) ?? null },
    sources: rn.error ? { error: errorOf(rn.error)! } : { data: sourceStates(rn.data as RunRow[]) },
  }
}
