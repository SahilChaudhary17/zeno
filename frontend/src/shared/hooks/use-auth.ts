import { useContext } from 'react'
import { AuthContext } from '@/shared/lib/auth-context-object'

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside <AuthProvider>')
  return auth
}
