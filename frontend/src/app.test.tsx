import { render, screen } from '@testing-library/react'
import App from '@/app'

test('renders the Home page', () => {
  render(<App />)
  expect(screen.getByRole('status')).toHaveTextContent(/Loading/)
})
