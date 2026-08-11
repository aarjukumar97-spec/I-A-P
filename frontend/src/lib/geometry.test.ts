import { describe, expect, it } from 'vitest'

import { colorForLabel, normalizeBox, polygonPoints } from './geometry'

describe('geometry helpers', () => {
  it('normalizes a reverse box drag', () => {
    expect(normalizeBox({ x: 8, y: 12 }, { x: 2, y: 4 })).toEqual({
      x: 2,
      y: 4,
      width: 6,
      height: 8,
    })
  })

  it('returns stable label colors', () => {
    expect(colorForLabel('vehicle')).toBe(colorForLabel('vehicle'))
    expect(colorForLabel('vehicle')).not.toBe(colorForLabel('person'))
  })

  it('serializes SVG polygon points', () => {
    expect(polygonPoints([{ x: 1, y: 2 }, { x: 3, y: 4 }])).toBe('1,2 3,4')
  })
})

