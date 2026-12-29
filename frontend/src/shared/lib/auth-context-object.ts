import { createContext } from 'react'
import type { LoginRequest, OnboardingRequest, SignupRequest, User } from '@/shared/types/api'

export interface AuthState {
  status: 'loading' | 'authed' | 'anon' | 'unreachable'
  user: User | null
}

interface AuthContextValue extends AuthState {
  retry: () => void
  login: (request: LoginRequest) => Promise<void>
  signup: (request: SignupRequest) => Promise<void>
  completeOnboarding: (request: OnboardingRequest) => Promise<void>
  logout: () => Promise<void>
  logoutAll: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)
