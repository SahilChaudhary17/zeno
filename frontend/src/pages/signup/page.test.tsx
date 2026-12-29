import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ContextType } from 'react'
import { MemoryRouter } from 'react-router'
import SignupPage from '@/pages/signup/page'
import { AuthContext } from '@/shared/lib/auth-context-object'

function setup() {
  const login = vi.fn(() => Promise.resolve())
  const auth = { status: 'anon', user: null, login } as unknown as ContextType<typeof AuthContext>
  render(
    <AuthContext value={auth}>
      <MemoryRouter>
        <SignupPage />
      </MemoryRouter>
    </AuthContext>,
  )
  return { login, user: userEvent.setup() }
}

const rule = (name: RegExp) => screen.getByText(name, { selector: 'li' })

test('checks the password as it is typed and only then allows signing up', async () => {
  const { user } = setup()
  const submit = screen.getByRole('button', { name: 'Create account' })
  await user.type(screen.getByLabelText('Email'), 'sam@example.com')
  await user.type(screen.getByLabelText('Password'), 'abc')
  expect(rule(/lowercase/)).toHaveTextContent('done')
  expect(rule(/uppercase/)).toHaveTextContent('not yet')
  expect(submit).toBeDisabled()

  await user.type(screen.getByLabelText('Password'), 'DEF-123')
  await user.type(screen.getByLabelText('Confirm password'), 'abcDEF-12')
  expect(rule(/match/)).toHaveTextContent('not yet')
  await user.type(screen.getByLabelText('Confirm password'), '3')
  expect(rule(/match/)).toHaveTextContent('done')
  expect(submit).toBeEnabled()
})

test('opens the demo account in one click', async () => {
  const { user, login } = setup()
  await user.click(screen.getByRole('button', { name: 'Just looking? Use the demo account' }))
  expect(login).toHaveBeenCalledWith({ email: 'alex@zeno.demo', password: 'ZenoDemo@2026' })
})
