import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { openHome, serveHome } from '@/pages/home/test-utils'
import type { Block, Meeting } from '@/shared/types/api'

const focus = (date: string): Block => ({
  id: 1,
  date,
  start: '09:00',
  end: '11:00',
  title: 'Deep work',
  kind: 'focus',
})

const standup = (date: string): Meeting => ({
  id: 7,
  date,
  start: '10:00',
  end: '10:30',
  title: 'Standup',
  kind: 'other',
  category: 'work',
})

afterEach(() => vi.unstubAllGlobals())

test('meetings show in Your day next to blocks', async () => {
  serveHome((date) => ({ blocks: [focus(date)], meetings: [standup(date)] }))
  openHome()

  expect(await screen.findByText('Standup')).toBeInTheDocument()
  expect(screen.getAllByText('Deep work')[0]).toBeInTheDocument() // the dial may name it too
  expect(screen.getByText('1 block · 1 meeting · 2h planned')).toBeInTheDocument()
})

test('removing a meeting deletes the event, not a block', async () => {
  const user = userEvent.setup()
  const api = serveHome((date) => ({ meetings: [standup(date)] }))
  openHome()

  await user.click(await screen.findByRole('button', { name: 'Remove meeting: Standup' }))

  await waitFor(() =>
    expect(api.sent).toContainEqual(
      expect.objectContaining({ tool: 'event.delete', args: { event_ref: 7 } }),
    ),
  )
})
