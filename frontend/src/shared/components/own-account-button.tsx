import { toast } from 'sonner'
import { Button } from '@/shared/components/ui/button'
import { useApi } from '@/shared/hooks/use-api'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'

/** Leaves the demo for the signup page. */
export function OwnAccountButton({ className }: { className?: string }) {
  const api = useApi()
  const leave = async () => {
    try {
      await api('/auth/logout', { method: 'POST' })
      window.location.assign('/signup')
    } catch (caught) {
      toast.error(errorMessage(caught))
    }
  }
  return (
    <Button type="button" size="sm" className={className} onClick={() => void leave()}>
      {strings.demo.own}
    </Button>
  )
}
