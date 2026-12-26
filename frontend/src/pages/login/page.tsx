import { LoginForm } from '@/pages/login/components/login-form'
import { AuthLayout } from '@/shared/components/auth-layout'

export default function LoginPage() {
  return (
    <AuthLayout>
      <LoginForm />
    </AuthLayout>
  )
}
