import type { BoxGeometry, Point } from '../types'

export function normalizeBox(start: Point, end: Point): BoxGeometry {
  return {
    x: Math.min(start.x, end.x),
    y: Math.min(start.y, end.y),
    width: Math.abs(end.x - start.x),
    height: Math.abs(end.y - start.y),
  }
}

export function colorForLabel(label: string): string {
  let hash = 0
  for (let index = 0; index < label.length; index += 1) {
    hash = label.charCodeAt(index) + ((hash << 5) - hash)
  }
  return `hsl(${Math.abs(hash) % 360} 82% 62%)`
}

export function polygonPoints(points: Point[]): string {
  return points.map((point) => `${point.x},${point.y}`).join(' ')
}

