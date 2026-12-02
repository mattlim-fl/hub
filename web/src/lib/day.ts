/** Dates in London, where "today" is. Pure functions: tested in day.test.ts. */

export const TZ = 'Europe/London'

function parts(at: Date, tz: string) {
  const p = new Intl.DateTimeFormat('en-GB', {
    timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
  }).formatToParts(at)
  const get = (t: string) => Number(p.find((x) => x.type === t)?.value)
  return { y: get('year'), m: get('month'), d: get('day'), h: get('hour'), min: get('minute'), s: get('second') }
}

/** The date (YYYY-MM-DD) it is in tz at this instant. */
export function dateIn(at: Date, tz = TZ): string {
  const { y, m, d } = parts(at, tz)
  return `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
}

/** The instant a date's midnight falls in tz. */
export function midnightIn(date: string, tz = TZ): Date {
  const [y, m, d] = date.split('-').map(Number)
  const guess = Date.UTC(y, m - 1, d)
  // How far tz's wall clock is from UTC at that moment, then correct once (exact away from a DST jump).
  const w = parts(new Date(guess), tz)
  const offset = Date.UTC(w.y, w.m - 1, w.d, w.h, w.min, w.s) - guess
  return new Date(guess - offset)
}

export function addDays(date: string, n: number): string {
  const [y, m, d] = date.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10)
}

/** [start, end) of today in London, as instants. */
export function todayBounds(now = new Date()) {
  const today = dateIn(now)
  return { today, start: midnightIn(today), end: midnightIn(addDays(today, 1)) }
}

export const fmt = (iso: string | Date, opts: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat('en-GB', { timeZone: TZ, ...opts }).format(new Date(iso))
export const hm = (iso: string) => fmt(iso, { hour: '2-digit', minute: '2-digit' })
/** A date-only string, read at midday UTC so it stays that day in London. */
export const dateOnly = (d: string) => new Date(`${d}T12:00:00Z`)
