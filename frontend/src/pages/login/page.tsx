import { LoginForm } from '@/pages/login/components/login-form'
import { AuthLayout } from '@/shared/components/auth-layout'
import { DemoAccess } from '@/shared/components/demo-access'

export default function LoginPage() {
  return (
    <AuthLayout>
      <LoginForm />
      <DemoAccess />
    </AuthLayout>
  )
}
