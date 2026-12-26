import { Navigate, Outlet } from 'react-router'
import { useAuth } from '@/shared/hooks/use-auth'

/** Sits inside RequireAuth: sends a new account through onboarding first. */
export function RequireOnboarded() {
  const { user } = useAuth()
  return user?.onboarded ? <Outlet /> : <Navigate to="/onboarding" replace />
}
