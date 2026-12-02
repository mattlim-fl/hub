import { describe, expect, it } from 'vitest'
import { addDays, dateIn, midnightIn, todayBounds } from './day'

describe('London days', () => {
  it('winter: midnight is 00:00 UTC', () => {
    expect(midnightIn('2026-12-02').toISOString()).toBe('2026-12-02T00:00:00.000Z')
  })
  it('summer: midnight is 23:00 UTC the day before', () => {
    expect(midnightIn('2026-07-01').toISOString()).toBe('2026-06-30T23:00:00.000Z')
  })
  it('the day the clocks go forward is 23 hours long', () => {
    const { start, end } = todayBounds(new Date('2026-03-29T12:00:00Z'))
    expect(start.toISOString()).toBe('2026-03-29T00:00:00.000Z')
    expect(end.toISOString()).toBe('2026-03-29T23:00:00.000Z')
  })
  it('the day the clocks go back is 25 hours long', () => {
    const { start, end } = todayBounds(new Date('2026-10-25T12:00:00Z'))
    expect(start.toISOString()).toBe('2026-10-24T23:00:00.000Z')
    expect(end.toISOString()).toBe('2026-10-26T00:00:00.000Z')
  })
  it('just after midnight in BST is already the next day', () => {
    expect(dateIn(new Date('2026-07-01T23:30:00Z'))).toBe('2026-07-02')
  })
  it('adds days across month ends', () => {
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01')
  })
})
