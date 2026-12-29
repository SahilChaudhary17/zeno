import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { openHome, serveHome } from '@/pages/home/test-utils'
import type { FocusTimer } from '@/shared/types/api'

function serve(timer: FocusTimer | null = null) {
  const api = serveHome(() => ({ focus: { minutes: 0, sessions: 0, timer } }))
  return { ...api, calls: () => api.sent.map(({ tool, args }) => ({ tool, args })) }
}

function running(minutes: number, leftSeconds: number): FocusTimer {
  return {
    id: 'started',
    date: '2026-12-29',
    minutes,
    running: true,
    left_seconds: leftSeconds,
    ends_at: new Date(Date.now() + leftSeconds * 1000).toISOString(),
  }
}

async function timerCard() {
  const heading = await screen.findByText('Focus timer')
  return within(heading.closest('[data-slot="card"]') as HTMLElement)
}

beforeEach(() => localStorage.clear())
afterEach(() => vi.unstubAllGlobals())

test('a preset or a length of your own starts the timer', async () => {
  const user = userEvent.setup()
  const api = serve()
  openHome()
  const card = await timerCard()
  expect(card.getByRole('timer')).toHaveTextContent('25:00')
  await user.click(card.getByRole('radio', { name: '50 min deep' }))
  expect(card.getByRole('timer')).toHaveTextContent('50:00')

  await user.click(card.getByRole('radio', { name: 'Custom' }))
  const length = card.getByRole('spinbutton', { name: 'Timer length in minutes' })
  await user.clear(length)
  await user.type(length, '0')
  expect(card.getByRole('button', { name: 'Start' })).toBeDisabled()
  await user.clear(length)
  await user.type(length, '40')
  expect(card.getByRole('timer')).toHaveTextContent('40:00')
  await user.click(card.getByRole('button', { name: 'Start' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.calls()).toEqual([{ tool: 'focus.start', args: { minutes: 40 } }])
  expect(localStorage.getItem('zeno.focus.custom')).toBe('40')
})

test('a running timer, from anywhere, can be paused and given more time', async () => {
  const user = userEvent.setup()
  const api = serve(running(30, 600))
  openHome()
  const card = await timerCard()
  expect(await card.findByText('Focusing')).toBeInTheDocument()
  expect(card.getByText('30 min timer')).toBeInTheDocument()
  expect(card.getByRole('timer')).toHaveTextContent(/^(10:00|09:5\d)$/)
  expect(card.queryByRole('radio', { name: 'Custom' })).not.toBeInTheDocument()

  await user.click(card.getByRole('button', { name: 'Add 5 minutes' }))
  await user.click(card.getByRole('button', { name: 'Pause' }))
  await waitFor(() => expect(api.sent).toHaveLength(2))
  expect(api.calls()).toEqual([
    { tool: 'focus.update', args: { add_minutes: 5 } },
    { tool: 'focus.pause', args: {} },
  ])
})

test('time already focused cannot be taken off', async () => {
  serve(running(30, 120)) // 28 minutes gone by
  openHome()
  const card = await timerCard()
  expect(await card.findByRole('button', { name: 'Take 5 minutes off' })).toBeDisabled()
})

test('a paused timer resumes, stops with its time saved, or resets', async () => {
  const user = userEvent.setup()
  const api = serve({ ...running(25, 900), running: false, ends_at: null })
  openHome()
  const card = await timerCard()
  expect(await card.findByText('Paused')).toBeInTheDocument()
  expect(card.getByRole('timer')).toHaveTextContent('15:00')
  await user.click(card.getByRole('button', { name: 'Resume' }))
  await user.click(card.getByRole('button', { name: 'Stop' }))
  await user.click(card.getByRole('button', { name: 'Reset' }))
  await waitFor(() => expect(api.sent).toHaveLength(3))
  expect(api.calls()).toEqual([
    { tool: 'focus.resume', args: {} },
    { tool: 'focus.stop', args: { save: true } },
    { tool: 'focus.stop', args: { save: false } },
  ])
})
