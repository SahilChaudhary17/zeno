import { LogIn } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'
import { GoogleButton } from '@/shared/components/google/google-button'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/components/ui/dialog'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { useApi } from '@/shared/hooks/use-api'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'
import type { SignInMethods as Methods } from '@/shared/types/api'

const t = strings.profile.signIn

interface SignInMethodsProps {
  methods: Methods
  onChange: () => void
}

/** Unlinking needs the password, which then stays as the way to sign in. */
function UnlinkGoogle({ onUnlinked }: { onUnlinked: () => void }) {
  const api = useApi()
  const [open, setOpen] = useState(false)
  const [password, setPassword] = useState('')
  const [pending, setPending] = useState(false)

  const unlink = async (event: FormEvent) => {
    event.preventDefault()
    setPending(true)
    try {
      await api('/auth/google', { method: 'DELETE', body: { password } })
      toast(t.unlinkedToast)
      setOpen(false)
      onUnlinked()
    } catch (caught) {
      toast.error(errorMessage(caught))
    } finally {
      setPassword('')
      setPending(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          {t.unlink}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={unlink} className="flex flex-col gap-4">
          <DialogHeader>
            <DialogTitle>{t.unlinkTitle}</DialogTitle>
            <DialogDescription>{t.unlinkHint}</DialogDescription>
          </DialogHeader>
          <div className="flex flex-col gap-2">
            <Label htmlFor="unlink-password">{strings.fields.password}</Label>
            <Input
              id="unlink-password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button type="submit" variant="destructive" disabled={pending}>
              {t.unlinkConfirm}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

export function SignInMethods({ methods, onChange }: SignInMethodsProps) {
  return (
    <SectionCard title={t.title} icon={LogIn}>
      <dl className="flex flex-col gap-3 text-sm">
        <div className="flex items-center justify-between gap-2">
          <dt className="font-medium">{t.password}</dt>
          <dd className="text-muted-foreground">
            {methods.password ? t.passwordSet : t.passwordNone}
          </dd>
        </div>
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between gap-2">
            <dt className="font-medium">{t.google}</dt>
            <dd className="text-muted-foreground">
              {methods.google_email ? t.linked(methods.google_email) : t.notLinked}
            </dd>
          </div>
          {methods.google_email ? (
            methods.password ? (
              <div className="self-end">
                <UnlinkGoogle onUnlinked={onChange} />
              </div>
            ) : (
              <p className="text-xs text-muted-foreground">{t.unlinkNeedsPassword}</p>
            )
          ) : (
            methods.google_available && <GoogleButton intent="link" label={t.link} />
          )}
        </div>
      </dl>
    </SectionCard>
  )
}
