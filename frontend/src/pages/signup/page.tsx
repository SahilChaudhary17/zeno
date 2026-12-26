import { SignupForm } from '@/pages/signup/components/signup-form'
import { AuthLayout } from '@/shared/components/auth-layout'

export default function SignupPage() {
  return (
    <AuthLayout>
      <SignupForm />
    </AuthLayout>
  )
}
