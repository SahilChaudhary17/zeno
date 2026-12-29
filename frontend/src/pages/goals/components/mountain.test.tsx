import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from '@/app'
import { placeMarkers } from '@/pages/goals/lib/markers'
import { HEIGHT, LOWEST, HIGHEST, spread, WIDTH } from '@/pages/goals/lib/road'
import { serveHome } from '@/pages/home/test-utils'
import { addDays } from '@/shared/lib/format'
import type { Goal, GoalsPage } from '@/shared/types/planner'

const TODAY = '2026-12-29'

function goal(id: number, name: string, extra: Partial<Goal> = {}): Goal {
  return {
    id,
    name,
    why: null,
    notes: null,
    target_date: null,
    jar_id: null,
    habit_id: null,
    completed_on: null,
    milestones: [],
    percent: 0,
    days_left: null,
    pace_days: null,
    done_this_month: 0,
    ...extra,
  }
}

function page(goals: Goal[], extra: Partial<GoalsPage> = {}): GoalsPage {
  return {
    today: TODAY,
    goals,
    jars: [],
    habits: [],
    trips: [],
    completed_trips: [],
    week: [],
    tasks: [],
    ...extra,
  }
}

/** Serves the goals page; every tool call sent is recorded. */
function serveGoals(data: GoalsPage) {
  const { sent } = serveHome()
  const rest = globalThis.fetch
  vi.stubGlobal('fetch', async (path: string, init?: RequestInit) =>
    path.endsWith('/pages/goals') ? Response.json(data) : rest(path, init),
  )
  window.history.pushState({}, '', '/goals')
  render(<App />)
  return sent
}

const marathon = goal(1, 'Run a marathon', {
  percent: 50,
  target_date: '2027-03-12',
  why: 'More energy',
  milestones: [
    { id: 11, title: 'Run 10 km', done: true, done_on: TODAY },
    { id: 12, title: 'Run 21 km', done: false, done_on: null },
  ],
})
const swim = goal(2, 'Learn to swim', { percent: 100, completed_on: '2026-12-20' })
const piano = goal(3, 'Play piano')

afterEach(() => vi.unstubAllGlobals())

test('each marker is a goal with the day it was or is to be reached', async () => {
  serveGoals(page([marathon, piano, swim]))
  // Numbered from the summit down: the reached goal sits highest.
  expect(
    await screen.findByRole('button', { name: '01: Learn to swim, Done Dec 20. Open details' }),
  ).toBeInTheDocument()
  expect(
    screen.getByRole('button', { name: '02: Run a marathon, By Mar 12, 2027. Open details' }),
  ).toBeInTheDocument()
  expect(
    screen.getByRole('button', { name: '03: Play piano, No date. Open details' }),
  ).toBeInTheDocument()
  expect(screen.getByText('1 of 3 reached')).toBeInTheDocument()
})

test('the banner is the mountain, with the page title and the new-goal button', async () => {
  serveGoals(page([marathon]))
  const banner = within(await screen.findByRole('region', { name: 'Progress toward each goal' }))
  expect(banner.getByRole('heading', { level: 1, name: 'Goals' })).toBeInTheDocument()
  expect(banner.getByText('Where you’re heading, and the next step')).toBeInTheDocument()
  expect(banner.getByRole('button', { name: 'New goal' })).toBeInTheDocument()
  expect(await banner.findByRole('button', { name: /^01: Run a marathon/ })).toBeInTheDocument()
  // One mountain on the page: the banner. Each card carries its marker's number.
  expect(screen.getAllByRole('button', { name: /Open details$/ })).toHaveLength(1)
  expect(screen.getByLabelText('Marker 01 on the mountain')).toBeInTheDocument()
})

test('a marker opens the goal and it can be marked completed there', async () => {
  const user = userEvent.setup()
  const sent = serveGoals(page([marathon]))
  await user.click(await screen.findByRole('button', { name: /^01: Run a marathon/ }))
  const dialog = within(await screen.findByRole('dialog'))
  expect(dialog.getByRole('heading', { name: 'Run a marathon' })).toBeInTheDocument()
  expect(dialog.getByText('More energy')).toBeInTheDocument()
  expect(dialog.getByText('Run 21 km')).toBeInTheDocument()
  expect(dialog.getByText('Next: Run 21 km')).toBeInTheDocument()

  await user.click(dialog.getByRole('button', { name: 'Mark completed' }))
  expect(sent).toContainEqual(
    expect.objectContaining({ tool: 'goal.complete', args: { goal_ref: 1 } }),
  )
  expect(sent.some((s) => s.tool === 'goal.delete')).toBe(false)
})

test('a reached goal shows its day and can be reopened', async () => {
  const user = userEvent.setup()
  const sent = serveGoals(page([swim]))
  await user.click(await screen.findByRole('button', { name: /^01: Learn to swim/ }))
  const dialog = within(await screen.findByRole('dialog'))
  expect(dialog.getByText('Completed on December 20, 2026')).toBeInTheDocument()
  expect(dialog.queryByRole('button', { name: 'Mark completed' })).not.toBeInTheDocument()
  await user.click(dialog.getByRole('button', { name: 'Reopen' }))
  expect(sent).toContainEqual(
    expect.objectContaining({ tool: 'goal.reopen', args: { goal_ref: 2 } }),
  )
})

test('reached goals are listed apart from the ones still being climbed', async () => {
  serveGoals(page([marathon, swim]))
  const climbing = within(await screen.findByRole('region', { name: 'Climbing' }))
  const reached = within(screen.getByRole('region', { name: 'Reached' }))
  expect(climbing.getByRole('heading', { name: 'Run a marathon' })).toBeInTheDocument()
  expect(reached.getByRole('heading', { name: 'Learn to swim' })).toBeInTheDocument()
  expect(climbing.queryByText('Learn to swim')).not.toBeInTheDocument()
})

test('trips can be completed once they start, and completed ones reopened', async () => {
  const user = userEvent.setup()
  const trip = (id: number, title: string, date: string, completed_on: string | null = null) => ({
    id,
    title,
    date,
    kind: 'trip' as const,
    start: null,
    end: null,
    category: 'trips',
    budget_minor: null,
    completed_on,
    source: 'zeno' as const,
  })
  const sent = serveGoals(
    page([], {
      trips: [
        { ...trip(5, 'Goa', addDays(TODAY, -2)), packing: [] },
        { ...trip(6, 'Paris', addDays(TODAY, 9)), packing: [] },
      ],
      completed_trips: [trip(7, 'Rome', '2026-11-02', '2026-11-08')],
    }),
  )
  await user.click(await screen.findByRole('radio', { name: 'Trips' }))
  const buttons = await screen.findAllByRole('button', { name: 'Mark completed' })
  expect(buttons).toHaveLength(1) // Paris has not started yet
  await user.click(buttons[0])
  expect(sent).toContainEqual(
    expect.objectContaining({ tool: 'trip.complete', args: { event_ref: 5 } }),
  )

  const done = within(screen.getByRole('region', { name: 'Completed trips' }))
  expect(done.getByText('Completed on November 8')).toBeInTheDocument()
  await user.click(done.getByRole('button', { name: 'Reopen' }))
  expect(sent).toContainEqual(
    expect.objectContaining({ tool: 'trip.reopen', args: { event_ref: 7 } }),
  )
})

test('markers never sit on top of each other, and stay in the scene', () => {
  const many = Array.from({ length: 14 }, (_, i) =>
    goal(i + 1, `Goal ${i}`, i < 4 ? { percent: 100, completed_on: TODAY } : { percent: 40 }),
  )
  const markers = placeMarkers(many)
  expect(markers).toHaveLength(14)
  for (const m of markers) {
    expect(m.x).toBeGreaterThan(0)
    expect(m.x).toBeLessThan(WIDTH)
    expect(m.y).toBeGreaterThan(0)
    expect(m.y).toBeLessThanOrEqual(HEIGHT)
  }
  // Few enough to fit: no two pin boxes (70 × 92 scene units, a phone's) touch.
  const few = placeMarkers(many.slice(0, 6))
  for (const a of few)
    for (const b of few)
      if (a !== b) expect(Math.abs(a.x - b.x) >= 70 || Math.abs(a.y - b.y) >= 92).toBe(true)
  const at = spread([0.5, 0.5, 0.5, 0.96, 0.96])
  const sorted = [...at].sort((a, b) => a - b)
  for (let i = 1; i < sorted.length; i++) expect(sorted[i] - sorted[i - 1]).toBeGreaterThan(0.05)
  expect(Math.min(...at)).toBeGreaterThanOrEqual(LOWEST)
  expect(Math.max(...at)).toBeLessThanOrEqual(HIGHEST)
})
