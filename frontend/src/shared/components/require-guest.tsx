import { Navigate, Outlet, useLocation } from 'react-router'
import { AuthStatusScreen } from '@/shared/components/auth-status-screen'
import { useAuth } from '@/shared/hooks/use-auth'

/** Login and signup. Also does the redirect once either form signs the user in. */
export function RequireGuest() {
  const { status } = useAuth()
  const from = (useLocation().state as { from?: string } | null)?.from

  if (status === 'loading') return <AuthStatusScreen />
  if (status === 'authed') return <Navigate to={from ?? '/'} replace />
  return <Outlet />
}
