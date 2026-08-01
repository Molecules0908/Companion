import { describe, expect, it } from 'vitest'

import { calculateDisplayTime } from '../src/utils/chatBubble.js'


describe('calculateDisplayTime', () => {
  it.each([
    ['', 3000],
    ['hi', 3160],
    ['a'.repeat(100), 11000],
    ['a'.repeat(1000), 15000],
  ])('calculates a bounded duration for %s', (message, expected) => {
    expect(calculateDisplayTime(message)).toBe(expected)
  })

  it('always stays between three and fifteen seconds', () => {
    expect(calculateDisplayTime('')).toBeGreaterThanOrEqual(3000)
    expect(calculateDisplayTime('x'.repeat(10000))).toBeLessThanOrEqual(15000)
  })
})
