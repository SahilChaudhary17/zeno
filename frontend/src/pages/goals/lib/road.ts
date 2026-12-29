/**
 * The winding road up the goals mountain, in the scene's own units (WIDTH × HEIGHT). Pure maths,
 * so marker placement is the same in the browser and in tests.
 */

// The mountain block at the right of the page banner. Its box keeps this ratio: as tall as the
// banner on wide screens, as wide as it on phones.
export const WIDTH = 1140
export const HEIGHT = 600
export const PEAK = { x: 900, y: 130 }

export interface Point {
  x: number
  y: number
}

type Segment = [Point, Point, Point, Point]

const p = (x: number, y: number): Point => ({ x, y })
// Cubic Bézier pieces from the foot of the mountain (bottom) to just under the snow (top).
const SEGMENTS: Segment[] = [
  [p(380, 600), p(470, 565), p(780, 588), p(760, 540)],
  [p(760, 540), p(742, 500), p(548, 508), p(562, 470)],
  [p(562, 470), p(578, 434), p(860, 452), p(862, 418)],
  [p(862, 418), p(864, 384), p(704, 388), p(722, 352)],
  [p(722, 352), p(738, 318), p(850, 300), p(880, 224)],
]
const PER_SEGMENT = 40
// The road narrows as it climbs away from the viewer.
const NEAR_WIDTH = 46
const FAR_WIDTH = 10

function bezier([a, b, c, d]: Segment, t: number): Point {
  const u = 1 - t
  return {
    x: u * u * u * a.x + 3 * u * u * t * b.x + 3 * u * t * t * c.x + t * t * t * d.x,
    y: u * u * u * a.y + 3 * u * u * t * b.y + 3 * u * t * t * c.y + t * t * t * d.y,
  }
}

/** Points along the road, bottom to top, with how far along each one is (0 to 1). */
export const SAMPLES: (Point & { at: number })[] = (() => {
  const points: Point[] = [SEGMENTS[0][0]]
  for (const segment of SEGMENTS) {
    for (let i = 1; i <= PER_SEGMENT; i++) points.push(bezier(segment, i / PER_SEGMENT))
  }
  const lengths = [0]
  for (let i = 1; i < points.length; i++) {
    const prev = points[i - 1]
    lengths.push(lengths[i - 1] + Math.hypot(points[i].x - prev.x, points[i].y - prev.y))
  }
  const total = lengths[lengths.length - 1]
  return points.map((p, i) => ({ ...p, at: lengths[i] / total }))
})()

export function roadWidth(at: number): number {
  return NEAR_WIDTH + (FAR_WIDTH - NEAR_WIDTH) * at
}

/** The centre of the road `at` of the way up, and the unit normal pointing to its left. */
export function pointAt(at: number): Point & { normal: Point } {
  const t = Math.min(Math.max(at, 0), 1)
  let i = SAMPLES.findIndex((s) => s.at >= t)
  if (i <= 0) i = 1
  const a = SAMPLES[i - 1]
  const b = SAMPLES[i]
  const f = b.at === a.at ? 0 : (t - a.at) / (b.at - a.at)
  const dx = b.x - a.x
  const dy = b.y - a.y
  const length = Math.hypot(dx, dy) || 1
  return {
    x: a.x + dx * f,
    y: a.y + dy * f,
    normal: { x: dy / length, y: -dx / length },
  }
}

/** The road's outline, as an SVG polygon `points` value. */
export function roadOutline(dx = 0, dy = 0): string {
  const left: string[] = []
  const right: string[] = []
  for (const s of SAMPLES) {
    const { normal } = pointAt(s.at)
    const half = roadWidth(s.at) / 2
    left.push(
      `${(s.x + normal.x * half + dx).toFixed(1)},${(s.y + normal.y * half + dy).toFixed(1)}`,
    )
    right.push(
      `${(s.x - normal.x * half + dx).toFixed(1)},${(s.y - normal.y * half + dy).toFixed(1)}`,
    )
  }
  return [...left, ...right.reverse()].join(' ')
}

/** The centre line, as an SVG polyline `points` value. */
export function centreLine(): string {
  return SAMPLES.map((s) => `${s.x.toFixed(1)},${s.y.toFixed(1)}`).join(' ')
}

// Where markers may sit along the road: not at the very foot, and not on the summit itself.
export const LOWEST = 0.06
export const HIGHEST = 0.96
const GAP = 0.085

/**
 * Moves the wanted positions apart, in their order, so no two markers sit on top of each other.
 * Returns the positions in the same order as given.
 */
export function spread(wanted: number[], lo = LOWEST, hi = HIGHEST): number[] {
  const order = wanted.map((at, i) => ({ at: Math.min(Math.max(at, lo), hi), i }))
  order.sort((a, b) => a.at - b.at || a.i - b.i)
  const gap = order.length > 1 ? Math.min(GAP, (hi - lo) / (order.length - 1)) : GAP
  for (let k = 1; k < order.length; k++) {
    order[k].at = Math.max(order[k].at, order[k - 1].at + gap)
  }
  for (let k = order.length - 1; k >= 0; k--) {
    const ceiling = k === order.length - 1 ? hi : order[k + 1].at - gap
    order[k].at = Math.max(Math.min(order[k].at, ceiling), lo)
  }
  const out = new Array<number>(wanted.length)
  for (const { at, i } of order) out[i] = at
  return out
}

/** How far up the road a goal belongs: reached goals at the top, the rest by their progress. */
export function wantedAt(percent: number, reached: boolean): number {
  if (reached) return HIGHEST
  return LOWEST + (HIGHEST - 0.08 - LOWEST) * (Math.min(Math.max(percent, 0), 100) / 100)
}

// A pin stands up from its tip: keep room above it for the pin itself.
const MARGIN = { x: 36, top: 95, bottom: 6 }

/** The marker's tip: beside the road, on the given side (1 left, -1 right), kept in the scene. */
export function markerTip(at: number, side: 1 | -1): Point {
  const { x, y, normal } = pointAt(at)
  const off = roadWidth(at) / 2 + 14
  return {
    x: Math.min(Math.max(x + normal.x * off * side, MARGIN.x), WIDTH - MARGIN.x),
    y: Math.min(Math.max(y + normal.y * off * side, MARGIN.top), HEIGHT - MARGIN.bottom),
  }
}
