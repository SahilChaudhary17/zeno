import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { openHome, serveHome } from '@/pages/home/test-utils'
import { addDays, mondayOf } from '@/shared/lib/format'
import { weekdayOf, type Weekday } from '@/shared/lib/weekdays'
import type { Habit } from '@/shared/types/api'

/** The home page with these habits, recording every tool call. */
const serve = (habits: (date: string) => Habit[]) => serveHome((date) => ({ habits: habits(date) }))

function runHabit(done: string[] = [], streak = 0, weekdays: Weekday[] = []): Habit {
  return {
    id: 7,
    name: 'Run',
    target_per_week: weekdays.length || 4,
    done_dates: done,
    streak,
    weekdays,
    due: true,
  }
}

/** Opens the habits card's own Add dialog: the home page has other Add buttons. */
async function openAddHabit(user: ReturnType<typeof userEvent.setup>) {
  const empty = await screen.findByText('No habits yet.')
  const card = empty.closest('[data-slot="card"]') as HTMLElement
  await user.click(within(card).getByRole('button', { name: /Add/ }))
}

afterEach(() => vi.unstubAllGlobals())

test('a habit shows its week, target and streak', async () => {
  serve((date) => [runHabit([date], 3)])
  openHome()
  expect(await screen.findByText('Run')).toBeInTheDocument()
  expect(screen.getByText('1 of 4 this week')).toBeInTheDocument()
  expect(screen.getByText('3d')).toBeInTheDocument()
})

test('ticking today logs it and ticking a done day unticks it', async () => {
  const user = userEvent.setup()
  const yesterdayDone = (date: string) => [runHabit([addDays(date, -1)])]
  const api = serve(yesterdayDone)
  openHome()
  await screen.findByText('Run')
  const date = api.today()
  const days = screen.getAllByRole('button', { pressed: false, name: /^Run, / })
  const todayButton = days.find((b) => b.className.includes('ring-2'))!

  await user.click(todayButton)
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({ tool: 'habit.log', args: { habit_ref: 7, date } })

  if (addDays(date, -1) >= mondayOf(date)) {
    await user.click(screen.getByRole('button', { pressed: true, name: /^Run, / }))
    await waitFor(() => expect(api.sent).toHaveLength(2))
    expect(api.sent[1]).toMatchObject({
      tool: 'habit.unlog',
      args: { habit_ref: 7, date: addDays(date, -1) },
    })
  }
})

test('days to come cannot be ticked', async () => {
  const api = serve(() => [runHabit()])
  openHome()
  await screen.findByText('Run')
  const date = api.today()
  const week = Array.from({ length: 7 }, (_, i) => addDays(mondayOf(date), i))
  const buttons = screen.getAllByRole('button', { name: /^Run, / })
  expect(buttons).toHaveLength(7)
  week.forEach((day, i) => {
    if (day > date) expect(buttons[i]).toBeDisabled()
    else expect(buttons[i]).toBeEnabled()
  })
})

test('stop tracking sends habit.archive without a confirmation step', async () => {
  const user = userEvent.setup()
  const api = serve(() => [runHabit()])
  openHome()
  await user.click(await screen.findByRole('button', { name: 'Stop tracking Run' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({ tool: 'habit.archive', args: { habit_ref: 7 } })
})

test('the edit dialog starts from the habit and sends the new values', async () => {
  const user = userEvent.setup()
  const api = serve(() => [runHabit()])
  openHome()
  await user.click(await screen.findByRole('button', { name: 'Edit Run' }))

  const dialog = within(await screen.findByRole('dialog'))
  const name = dialog.getByLabelText('Name')
  const perWeek = dialog.getByLabelText('Days per week')
  expect(name).toHaveValue('Run')
  expect(perWeek).toHaveValue(4)

  await user.clear(name)
  await user.type(name, 'Morning run')
  await user.clear(perWeek)
  await user.type(perWeek, '6')
  await user.click(dialog.getByRole('button', { name: 'Save' }))

  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({
    tool: 'habit.update',
    args: { habit_ref: 7, name: 'Morning run', target_per_week: 6 },
  })
})

test('a new habit is created from the add dialog', async () => {
  const user = userEvent.setup()
  const api = serve(() => [])
  openHome()
  expect(await screen.findByText('No habits yet.')).toBeInTheDocument()
  const card = screen.getByText('No habits yet.').closest('[data-slot="card"]') ?? document.body
  await user.click(within(card as HTMLElement).getByRole('button', { name: /Add/ }))
  const dialog = within(await screen.findByRole('dialog'))
  expect(dialog.getByLabelText('Days per week')).toHaveValue(5)
  await user.type(dialog.getByLabelText('Name'), 'Stretch')
  await user.click(dialog.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({
    tool: 'habit.create',
    args: { name: 'Stretch', target_per_week: 5 },
  })
})

test('weekday keys follow the calendar date, not the time zone', () => {
  expect(weekdayOf('2026-12-28')).toBe('mon')
  expect(weekdayOf('2027-01-03')).toBe('sun')
  expect(weekdayOf('2024-02-29')).toBe('thu')
})

test('the days picker shows only below seven days a week', async () => {
  const user = userEvent.setup()
  serve(() => [])
  openHome()
  await openAddHabit(user)
  const dialog = within(await screen.findByRole('dialog'))
  expect(dialog.getByRole('group', { name: 'Which days' })).toBeInTheDocument()
  expect(dialog.getByText(/Pick 5 days/)).toBeInTheDocument()

  const perWeek = dialog.getByLabelText('Days per week')
  await user.clear(perWeek)
  await user.type(perWeek, '7')
  expect(dialog.queryByRole('group', { name: 'Which days' })).not.toBeInTheDocument()
  await user.clear(perWeek)
  await user.type(perWeek, '1')
  expect(dialog.getByText(/Pick 1 day,/)).toBeInTheDocument()
})

test('a new habit can be set for chosen weekdays', async () => {
  const user = userEvent.setup()
  const api = serve(() => [])
  openHome()
  await openAddHabit(user)
  const dialog = within(await screen.findByRole('dialog'))
  await user.type(dialog.getByLabelText('Name'), 'Gym')
  const perWeek = dialog.getByLabelText('Days per week')
  await user.clear(perWeek)
  await user.type(perWeek, '2')
  await user.click(dialog.getByRole('button', { name: 'Thursday' }))
  await user.click(dialog.getByRole('button', { name: 'Monday' }))
  await user.click(dialog.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0].tool).toBe('habit.create')
  expect(api.sent[0].args).toEqual({ name: 'Gym', target_per_week: 2, weekdays: ['mon', 'thu'] })
})

test('days picked and then raised to seven a week are not sent', async () => {
  const user = userEvent.setup()
  const api = serve(() => [])
  openHome()
  await openAddHabit(user)
  const dialog = within(await screen.findByRole('dialog'))
  await user.type(dialog.getByLabelText('Name'), 'Floss')
  await user.click(dialog.getByRole('button', { name: 'Monday' }))
  const perWeek = dialog.getByLabelText('Days per week')
  await user.clear(perWeek)
  await user.type(perWeek, '7')
  await user.click(dialog.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0].args).toEqual({ name: 'Floss', target_per_week: 7 })
})

test('editing starts from the habit days, and clearing them sends any days', async () => {
  const user = userEvent.setup()
  const api = serve(() => [runHabit([], 0, ['mon', 'thu'])])
  openHome()
  await user.click(await screen.findByRole('button', { name: 'Edit Run' }))
  const dialog = within(await screen.findByRole('dialog'))
  expect(dialog.getByRole('button', { name: 'Monday' })).toHaveAttribute('data-state', 'on')
  expect(dialog.getByRole('button', { name: 'Thursday' })).toHaveAttribute('data-state', 'on')
  expect(dialog.getByRole('button', { name: 'Friday' })).toHaveAttribute('data-state', 'off')

  await user.click(dialog.getByRole('button', { name: 'Monday' }))
  await user.click(dialog.getByRole('button', { name: 'Thursday' }))
  await user.click(dialog.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0].tool).toBe('habit.update')
  expect(api.sent[0].args).toEqual({ habit_ref: 7, name: 'Run', target_per_week: 2, weekdays: [] })
})

test('the card lists its days and marks days off, which can still be ticked', async () => {
  const api = serve(() => [runHabit([], 0, ['mon', 'thu'])])
  openHome()
  expect(await screen.findByText(/0 of 2 this week · Mon · Thu/)).toBeInTheDocument()
  const date = api.today()
  const week = Array.from({ length: 7 }, (_, i) => addDays(mondayOf(date), i))
  const buttons = screen.getAllByRole('button', { name: /^Run, / })
  week.forEach((day, i) => {
    const off = !['mon', 'thu'].includes(weekdayOf(day))
    expect(buttons[i]).toHaveAttribute('data-off', String(off))
    expect(buttons[i].getAttribute('aria-label')!.endsWith(', day off')).toBe(off)
    if (day <= date) expect(buttons[i]).toBeEnabled()
  })
})
