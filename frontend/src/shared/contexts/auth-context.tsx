import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { ApiRequestError, useApi } from '@/shared/hooks/use-api'
import { consent, currentTouch } from '@/shared/lib/attribution'
import { AuthContext, type AuthState } from '@/shared/lib/auth-context-object'
import type { LoginRequest, MeResponse, OnboardingRequest, SignupRequest } from '@/shared/types/api'

interface AuthProviderProps {
  children: ReactNode
}

const SIGNED_OUT: AuthState = { status: 'anon', user: null }

export function AuthProvider({ children }: AuthProviderProps) {
  const api = useApi()
  const [state, setState] = useState<AuthState>({ status: 'loading', user: null })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let stale = false
    api<MeResponse>('/me')
      .then((me) => {
        if (!stale) setState({ status: 'authed', user: me.user })
      })
      .catch((error: unknown) => {
        if (stale) return
        const signedOut = error instanceof ApiRequestError && error.status === 401
        setState(signedOut ? SIGNED_OUT : { status: 'unreachable', user: null })
      })
    return () => {
      stale = true
    }
  }, [api, attempt])

  const retry = useCallback(() => {
    setState({ status: 'loading', user: null })
    setAttempt((n) => n + 1)
  }, [])

  const value = useMemo(() => {
    const signIn = async (path: string, body: LoginRequest | SignupRequest) => {
      const me = await api<MeResponse>(path, { method: 'POST', body })
      setState({ status: 'authed', user: me.user })
    }
    const signOut = async (path: string) => {
      try {
        await api(path, { method: 'POST' })
      } catch (error) {
        // An already-dead session is as good as logged out.
        if (!(error instanceof ApiRequestError && error.status === 401)) throw error
      }
      setState(SIGNED_OUT)
    }
    return {
      ...state,
      retry,
      login: (request: LoginRequest) => signIn('/auth/login', request),
      signup: (request: SignupRequest) =>
        signIn('/auth/signup', {
          ...request,
          analytics_consent: consent() === 'granted',
          attribution: currentTouch(),
        }),
      completeOnboarding: async (request: OnboardingRequest) => {
        const me = await api<MeResponse>('/onboarding/complete', { method: 'POST', body: request })
        setState({ status: 'authed', user: me.user })
      },
      logout: () => signOut('/auth/logout'),
      logoutAll: () => signOut('/auth/logout-all'),
    }
  }, [api, state, retry])

  return <AuthContext value={value}>{children}</AuthContext>
}
