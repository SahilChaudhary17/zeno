import { useEffect } from 'react'
import { toast } from 'sonner'
import { About } from '@/pages/profile/components/about'
import { Account } from '@/pages/profile/components/account'
import { SignInMethods } from '@/pages/profile/components/sign-in-methods'
import { PageShell } from '@/shared/components/page-shell'
import { useGoogleResult } from '@/shared/hooks/use-google-result'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { MeResponse, SignInMethods as Methods } from '@/shared/types/api'

const t = strings.profile

export default function ProfilePage() {
  const { data, error, refresh } = usePage<MeResponse>('/me')
  const methods = usePage<Methods>('/me/sign-in-methods')
  const google = useGoogleResult()

  useEffect(() => {
    if (google.error) toast.error(google.error)
    else if (google.ok === 'linked') toast(t.signIn.linkedToast)
  }, [google])

  return (
    <PageShell
      scene="home"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data && !!methods.data}
      error={error ?? methods.error}
      onRetry={refresh}
    >
      {() =>
        data &&
        methods.data && (
          <div className="grid items-start gap-4 lg:grid-cols-2">
            <div className="flex flex-col gap-4">
              <About user={data.user} />
              <SignInMethods methods={methods.data} onChange={methods.refresh} />
            </div>
            <Account
              methods={methods.data}
              confirmed={google.ok === 'confirmed'}
              onChange={methods.refresh}
            />
          </div>
        )
      }
    </PageShell>
  )
}
