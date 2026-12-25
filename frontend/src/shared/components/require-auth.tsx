import { Navigate, Outlet, useLocation } from 'react-router'
import { AuthStatusScreen } from '@/shared/components/auth-status-screen'
import { useAuth } from '@/shared/hooks/use-auth'

export function RequireAuth() {
  const { status } = useAuth()
  const location = useLocation()

  if (status === 'authed') return <Outlet />
  if (status === 'anon') {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  return <AuthStatusScreen />
}
