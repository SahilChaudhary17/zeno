/** What a new password needs. The server checks the same in custom_types/auth.py. */
export const PASSWORD_RULES = [
  { id: 'length', met: (password: string) => password.length >= 8 },
  { id: 'lower', met: (password: string) => /[a-z]/.test(password) },
  { id: 'upper', met: (password: string) => /[A-Z]/.test(password) },
  { id: 'number', met: (password: string) => /[0-9]/.test(password) },
  { id: 'symbol', met: (password: string) => /[^A-Za-z0-9]/.test(password) },
] as const

export const strongPassword = (password: string) => PASSWORD_RULES.every((r) => r.met(password))

export const validEmail = (email: string) => /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())
