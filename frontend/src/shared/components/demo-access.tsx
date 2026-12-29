import { useState } from 'react'
import { DEMO_ACCOUNT } from '@/globals'
import { Button } from '@/shared/components/ui/button'
import { FieldError } from '@/shared/components/ui/field'
import { useAuth } from '@/shared/hooks/use-auth'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'

const t = strings.demo

/** One click into the shared demo account, shown on the way in. */
export function DemoAccess() {
  const { login } = useAuth()
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function enter() {
    setError(null)
    setPending(true)
    try {
      await login(DEMO_ACCOUNT)
    } catch (caught) {
      setError(errorMessage(caught))
      setPending(false)
    }
  }

  return (
    <div className="mt-2 flex flex-col gap-2">
      <Button type="button" variant="outline" disabled={pending} onClick={enter}>
        {pending ? t.pending : t.enter}
      </Button>
      {error && <FieldError>{error}</FieldError>}
    </div>
  )
}
