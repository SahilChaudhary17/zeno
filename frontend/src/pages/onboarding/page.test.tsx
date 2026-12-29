import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from '@/app'
import type { MeResponse } from '@/shared/types/api'

const me = {
  user: {
    id: 1,
    email: 'sam@example.com',
    role: 'user',
    display_name: 'Sam',
    country: 'GB',
    timezone: 'Europe/London',
    locale: 'en-GB',
    currency: 'GBP',
    telemetry_consent: false,
    onboarded: false,
  },
} as MeResponse

afterEach(() => vi.unstubAllGlobals())

test('a new account is sent to onboarding and skipped steps are left out', async () => {
  const fetchMock = vi.fn(async (path: string) => {
    if (path.endsWith('/auth/countries')) return Response.json([{ code: 'GB', currency: 'GBP' }])
    return Response.json(
      path.endsWith('/onboarding/complete') ? { ...me, user: { ...me.user, onboarded: true } } : me,
    )
  })
  vi.stubGlobal('fetch', fetchMock)
  window.history.pushState({}, '', '/')
  render(<App />)
  const user = userEvent.setup()

  await screen.findByRole('heading', { name: 'About you' })
  expect(screen.queryByRole('button', { name: 'Skip this step' })).not.toBeInTheDocument()
  await screen.findByRole('option', { name: 'United Kingdom' })
  await user.click(screen.getByRole('button', { name: 'Continue' }))
  await user.click(screen.getByRole('button', { name: 'Skip this step' }))
  await user.click(screen.getByRole('button', { name: 'Continue' }))
  await user.click(screen.getByRole('button', { name: 'Skip this step' }))

  const call = fetchMock.mock.calls.find(([path]) => path.endsWith('/onboarding/complete'))
  const [, init] = call as unknown as [string, RequestInit]
  expect(JSON.parse(String(init.body))).toEqual({
    display_name: 'Sam',
    country: 'GB',
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    close_day_time: '21:00',
    quiet_start: '22:00',
    quiet_end: '07:00',
  })
})
