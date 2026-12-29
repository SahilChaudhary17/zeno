import { Download, KeyRound, ShieldAlert } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'
import { GoogleButton } from '@/shared/components/google/google-button'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { useApi } from '@/shared/hooks/use-api'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'
import type { SignInMethods } from '@/shared/types/api'

const t = strings.settings

/** The first password of an account made with Google. Needs a fresh Google confirmation,
 * which brings the browser back here with `confirmed`. */
function SetPassword({ confirmed, onSet }: { confirmed: boolean; onSet: () => void }) {
  const api = useApi()
  const [fresh, setFresh] = useState('')
  const [repeat, setRepeat] = useState('')

  const save = (event: FormEvent) => {
    event.preventDefault()
    if (fresh !== repeat) {
      toast.error(strings.errors.passwordMismatch)
      return
    }
    void api('/me/password', { method: 'POST', body: { new_password: fresh } })
      .then(() => {
        toast(t.set)
        onSet()
      })
      .catch((caught: unknown) => toast.error(errorMessage(caught)))
  }

  if (!confirmed) {
    return (
      <SectionCard title={t.setPassword} icon={KeyRound} description={t.setHint}>
        <GoogleButton intent="reauth" label={t.confirmGoogle} className="self-start" />
      </SectionCard>
    )
  }
  return (
    <SectionCard title={t.setPassword} icon={KeyRound} description={t.confirmedHint}>
      <form onSubmit={save} className="flex flex-col gap-2">
        <Label htmlFor="new-password">{t.fresh}</Label>
        <Input
          id="new-password"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          maxLength={128}
          value={fresh}
          onChange={(e) => setFresh(e.target.value)}
        />
        <Label htmlFor="repeat-password">{t.repeat}</Label>
        <Input
          id="repeat-password"
          type="password"
          autoComplete="new-password"
          required
          maxLength={128}
          value={repeat}
          onChange={(e) => setRepeat(e.target.value)}
        />
        <Button type="submit" className="self-start">
          {t.setPassword}
        </Button>
      </form>
    </SectionCard>
  )
}

interface AccountProps {
  methods: SignInMethods
  /** Back from confirming with Google, to set a first password. */
  confirmed: boolean
  onChange: () => void
}

export function Account({ methods, confirmed, onChange }: AccountProps) {
  const api = useApi()
  const [current, setCurrent] = useState('')
  const [fresh, setFresh] = useState('')
  const [confirm, setConfirm] = useState('')

  const attempt = async (action: () => Promise<void>) => {
    try {
      await action()
    } catch (caught) {
      toast.error(errorMessage(caught))
    }
  }
  const changePassword = (event: FormEvent) => {
    event.preventDefault()
    void attempt(async () => {
      await api('/me/password', {
        method: 'POST',
        body: { current_password: current, new_password: fresh },
      })
      setCurrent('')
      setFresh('')
      toast(t.changed)
    })
  }
  const download = () =>
    void attempt(async () => {
      const data = await api('/privacy/export')
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
      )
      const link = document.createElement('a')
      link.href = url
      link.download = 'zeno-data.json'
      link.click()
      URL.revokeObjectURL(url)
    })
  const remove = (event: FormEvent) => {
    event.preventDefault()
    void attempt(async () => {
      await api('/privacy/account', { method: 'DELETE', body: { password: confirm } })
      window.location.assign('/signup')
    })
  }

  return (
    <div className="flex flex-col gap-4">
      {!methods.password ? (
        <SetPassword confirmed={confirmed} onSet={onChange} />
      ) : (
        <SectionCard title={t.password} icon={KeyRound}>
          <form onSubmit={changePassword} className="flex flex-col gap-2">
            <Label htmlFor="current-password">{t.current}</Label>
            <Input
              id="current-password"
              type="password"
              autoComplete="current-password"
              required
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
            />
            <Label htmlFor="new-password">{t.fresh}</Label>
            <Input
              id="new-password"
              type="password"
              autoComplete="new-password"
              required
              minLength={8}
              value={fresh}
              onChange={(e) => setFresh(e.target.value)}
            />
            <Button type="submit" className="self-start">
              {t.password}
            </Button>
          </form>
        </SectionCard>
      )}
      <SectionCard title={t.data} icon={Download}>
        <Button variant="outline" className="self-start" onClick={download}>
          {t.export}
        </Button>
      </SectionCard>
      <SectionCard
        title={t.delete}
        icon={ShieldAlert}
        description={methods.password ? t.deleteHint : t.deleteNeedsPassword}
      >
        {methods.password && (
          <form onSubmit={remove} className="flex flex-col gap-2">
            <Label htmlFor="delete-password">{t.confirmPassword}</Label>
            <Input
              id="delete-password"
              type="password"
              autoComplete="current-password"
              required
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
            />
            <Button type="submit" variant="destructive" className="self-start">
              {t.deleteConfirm}
            </Button>
          </form>
        )}
      </SectionCard>
    </div>
  )
}
