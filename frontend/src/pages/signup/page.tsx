import { SignupForm } from '@/pages/signup/components/signup-form'
import { AuthLayout } from '@/shared/components/auth-layout'
import { DemoAccess } from '@/shared/components/demo-access'

export default function SignupPage() {
  return (
    <AuthLayout>
      <SignupForm />
      <DemoAccess />
    </AuthLayout>
  )
}
