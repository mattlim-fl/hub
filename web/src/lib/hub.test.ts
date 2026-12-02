import { describe, expect, it } from 'vitest'
import { orderTasks, sourceStates } from './hub'

describe('sourceStates', () => {
  it('takes the newest finished run per source and its last good one', () => {
    const rows = [
      { source: 'inbox', status: 'running', finished_at: null },
      { source: 'calendar', status: 'failed', finished_at: '2026-12-02T09:10:00Z' },
      { source: 'inbox', status: 'ok', finished_at: '2026-12-02T09:00:00Z' },
      { source: 'calendar', status: 'failed', finished_at: '2026-12-02T09:00:00Z' },
      { source: 'calendar', status: 'ok', finished_at: '2026-12-02T08:50:00Z' },
    ]
    expect(sourceStates(rows)).toEqual([
      { source: 'calendar', status: 'failed', finished_at: '2026-12-02T09:10:00Z', last_ok: '2026-12-02T08:50:00Z' },
      { source: 'inbox', status: 'ok', finished_at: '2026-12-02T09:00:00Z', last_ok: '2026-12-02T09:00:00Z' },
    ])
  })
})

describe('orderTasks', () => {
  it('puts overdue first, then higher priority', () => {
    const t = (title: string, due: string, priority: number) => ({ title, due, priority, project: null, url: null })
    expect(orderTasks([t('a', '2026-12-02', 1), t('b', '2026-11-29', 1), t('c', '2026-12-02', 4)]).map((x) => x.title))
      .toEqual(['b', 'c', 'a'])
  })
})
