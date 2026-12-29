import { Download, KeyRound, ShieldAlert } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'
import { PasswordCriteria } from '@/shared/components/criteria-list'
import { OwnAccountButton } from '@/shared/components/own-account-button'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { useApi } from '@/shared/hooks/use-api'
import { errorMessage } from '@/shared/lib/error-message'
import { strongPassword } from '@/shared/lib/password'
import { strings } from '@/shared/lib/strings'

const t = strings.settings

interface AccountProps {
  /** The shared demo account: nothing that would take it from others. */
  demo?: boolean
}

export function Account({ demo }: AccountProps) {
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

  const exportCard = (
    <SectionCard title={t.data} icon={Download}>
      <Button variant="outline" className="self-start" onClick={download}>
        {t.export}
      </Button>
    </SectionCard>
  )
  if (demo) {
    return (
      <div className="flex flex-col gap-4">
        <SectionCard
          title={strings.demo.accountTitle}
          icon={KeyRound}
          description={strings.demo.accountOff}
        >
          <OwnAccountButton className="self-start" />
        </SectionCard>
        {exportCard}
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-4">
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
          <PasswordCriteria password={fresh} />
          <Button type="submit" className="self-start" disabled={!strongPassword(fresh)}>
            {t.password}
          </Button>
        </form>
      </SectionCard>
      {exportCard}
      <SectionCard title={t.delete} icon={ShieldAlert} description={t.deleteHint}>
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
      </SectionCard>
    </div>
  )
}
