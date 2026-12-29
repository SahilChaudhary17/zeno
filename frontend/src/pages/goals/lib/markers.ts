import {
  HIGHEST,
  LOWEST,
  markerTip,
  PEAK,
  type Point,
  spread,
  wantedAt,
  WIDTH,
} from '@/pages/goals/lib/road'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { Goal } from '@/shared/types/planner'

const t = strings.goals
// Open goals are all shown (there are at most 12); reached ones fill the summit up to this.
const MAX_MARKERS = 14
// In mountain.css, in turn from the summit down.
const PIN_COLOURS = [1, 2, 3, 4, 5, 6].map((n) => `var(--climb-pin-${n})`)

export interface Marker {
  goal: Goal
  number: string
  colour: string
  x: number
  y: number
  /** Which side of the pin its date label goes (1 left, -1 right); null: no room for it. */
  labelSide: 1 | -1 | null
}

interface Box {
  l: number
  r: number
  t: number
  b: number
}

// Sizes in scene units. A pin is at its largest for the scene on a phone (it has a minimum
// size). Date labels show only on wide screens, where the scene is about 486px wide.
const PIN = { width: 70, height: 92 }
const PX = WIDTH / 486
const LABEL = { height: 17 * PX, perChar: 5.8 * PX, padding: 12 * PX, tick: 11 * PX }
const LABEL_GAP = 4 * PX
const WIDE_PIN = { width: 29 * PX, height: 37 * PX }
// Labels may reach left past the scene, over the banner's open sky.
const LABEL_LEFT = -250
const STEP = 0.01 // how far down the road to try next when a spot is taken

function hit(a: Box, b: Box): boolean {
  return a.l < b.r && b.l < a.r && a.t < b.b && b.t < a.b
}

function pinBox(x: number, y: number): Box {
  return { l: x - PIN.width / 2, r: x + PIN.width / 2, t: y - PIN.height, b: y }
}

/** The date label's box, beside the pin on the given side. */
export function labelBox(x: number, y: number, side: 1 | -1, text: string, done: boolean): Box {
  const width = LABEL.padding + text.length * LABEL.perChar + (done ? LABEL.tick : 0)
  const near = WIDE_PIN.width / 2 + LABEL_GAP
  const t = y - WIDE_PIN.height * 0.82
  const [l, r] = side === 1 ? [x - near - width, x - near] : [x + near, x + near + width]
  return { l, r, t, b: t + LABEL.height }
}

/** Where each goal's marker goes: up the road by progress, reached ones at the top, numbered
 * from the summit down. A marker whose spot is taken tries the other side of the road, then
 * moves down until it is clear. Then each date label (`label`) takes a free side, if any. */
export function placeMarkers(goals: Goal[], label: (goal: Goal) => string = () => ''): Marker[] {
  const open = goals.filter((g) => !g.completed_on)
  const reached = goals.filter((g) => g.completed_on)
  const shown = [...open, ...reached.slice(0, Math.max(MAX_MARKERS - open.length, 0))]
  const wanted = spread(shown.map((g) => wantedAt(g.percent, !!g.completed_on)))
  const order = shown.map((goal, i) => ({ goal, at: wanted[i] })).sort((a, b) => b.at - a.at)
  const placed: Marker[] = []
  let ceiling = HIGHEST
  for (const [i, { goal, at }] of order.entries()) {
    const preferred: 1 | -1 = i % 2 === 0 ? 1 : -1
    let spot: (Point & { at: number }) | null = null
    for (let tryAt = Math.min(at, ceiling); tryAt >= LOWEST && !spot; tryAt -= STEP) {
      for (const side of [preferred, -preferred as 1 | -1]) {
        const tip = markerTip(tryAt, side)
        const mine = pinBox(tip.x, tip.y)
        if (!placed.some((m) => hit(mine, pinBox(m.x, m.y)))) {
          spot = { ...tip, at: tryAt }
          break
        }
      }
    }
    // No clear spot left (a very full mountain): keep the wanted one.
    spot ??= { ...markerTip(at, preferred), at }
    ceiling = spot.at
    placed.push({
      goal,
      number: String(i + 1).padStart(2, '0'),
      colour: PIN_COLOURS[i % PIN_COLOURS.length],
      x: spot.x,
      y: spot.y,
      labelSide: null,
    })
  }
  // Labels go after every pin is down, so none hides a pin placed later.
  const taken = placed.map((m) => pinBox(m.x, m.y))
  for (const m of placed) {
    const text = label(m.goal)
    if (!text) continue
    const preferred: 1 | -1 = m.x > PEAK.x ? -1 : 1 // away from the summit's middle
    for (const side of [preferred, -preferred as 1 | -1]) {
      const box = labelBox(m.x, m.y, side, text, !!m.goal.completed_on)
      if (box.l >= LABEL_LEFT && box.r <= WIDTH && !taken.some((o) => hit(box, o))) {
        m.labelSide = side
        taken.push(box)
        break
      }
    }
  }
  return placed
}

export function when(goal: Goal, today: string, locale: string): string {
  const day = goal.completed_on ?? goal.target_date
  if (!day) return t.noDate
  const sameYear = day.slice(0, 4) === today.slice(0, 4)
  const text = formatDate(day, locale, {
    day: 'numeric',
    month: 'short',
    ...(sameYear ? {} : { year: 'numeric' }),
  })
  return goal.completed_on ? t.doneOn(text) : t.targetOn(text)
}
