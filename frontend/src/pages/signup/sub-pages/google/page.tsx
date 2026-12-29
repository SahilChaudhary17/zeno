import { GoogleSignupForm } from '@/pages/signup/sub-pages/google/components/google-signup-form'
import { AuthLayout } from '@/shared/components/auth-layout'

export default function GoogleSignupPage() {
  return (
    <AuthLayout>
      <GoogleSignupForm />
    </AuthLayout>
  )
}
