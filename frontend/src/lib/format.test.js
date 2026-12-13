import { describe, expect, it } from 'vitest'
import { money, timeAgo } from './format'

describe('format', () => {
  it('formats rupees', () => {
    expect(money('1299.5')).toBe('₹1,299.50')
    expect(money(null)).toBe('—')
  })
  it('shows relative times', () => {
    const now = Date.parse('2026-12-13T10:00:00Z')
    expect(timeAgo('2026-12-13T09:59:45Z', now)).toBe('just now')
    expect(timeAgo('2026-12-13T09:45:00Z', now)).toBe('15 min ago')
    expect(timeAgo('2026-12-13T07:00:00Z', now)).toBe('3 h ago')
  })
})
