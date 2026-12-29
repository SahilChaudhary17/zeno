import { UserRound } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { useApi } from '@/shared/hooks/use-api'
import { useAuth } from '@/shared/hooks/use-auth'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'
import type { User } from '@/shared/types/api'

const t = strings.profile

export function About({ user }: { user: User }) {
  const api = useApi()
  const { logout, logoutAll } = useAuth()
  const [name, setName] = useState(user.display_name)
  const [nickname, setNickname] = useState(user.nickname ?? '')

  const attempt = (action: () => Promise<unknown>) =>
    void action().catch((caught: unknown) => toast.error(errorMessage(caught)))
  const save = (event: FormEvent) => {
    event.preventDefault()
    attempt(async () => {
      await api('/me/settings', { method: 'PATCH', body: { display_name: name, nickname } })
      window.location.reload() // the greeting and menus read the signed-in user
    })
  }

  return (
    <SectionCard title={t.about} icon={UserRound} description={user.email}>
      <form onSubmit={save} className="flex flex-col gap-2">
        <Label htmlFor="display-name">{t.name}</Label>
        <Input
          id="display-name"
          required
          maxLength={80}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <Label htmlFor="nickname">{t.nickname}</Label>
        <Input
          id="nickname"
          maxLength={40}
          value={nickname}
          onChange={(e) => setNickname(e.target.value)}
        />
        <p className="text-xs text-muted-foreground">{t.nicknameHint}</p>
        <p className="text-sm">
          {t.region}: {user.country} · {user.currency}
        </p>
        <Button type="submit" className="self-start">
          {strings.save}
        </Button>
      </form>
      <div className="flex flex-wrap gap-2 border-t pt-3">
        <Button variant="outline" onClick={() => attempt(logout)}>
          {strings.nav.logout}
        </Button>
        {!user.demo && (
          <Button variant="outline" onClick={() => attempt(logoutAll)}>
            {strings.nav.logoutAll}
          </Button>
        )}
      </div>
    </SectionCard>
  )
}
