import { GoogleLinkForm } from '@/pages/login/sub-pages/google/components/google-link-form'
import { AuthLayout } from '@/shared/components/auth-layout'

export default function GoogleLinkPage() {
  return (
    <AuthLayout>
      <GoogleLinkForm />
    </AuthLayout>
  )
}
