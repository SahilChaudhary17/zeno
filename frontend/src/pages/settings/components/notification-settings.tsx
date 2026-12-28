import { Bell } from 'lucide-react'
import { BackgroundAlerts } from '@/shared/components/background-alerts'
import { SectionCard } from '@/shared/components/section-card'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Label } from '@/shared/components/ui/label'
import { useNotifications } from '@/shared/hooks/use-notifications'
import { strings } from '@/shared/lib/strings'
import type { NotificationKind } from '@/shared/types/api'

const t = strings.notifications

export function NotificationSettings() {
  const { list, setEnabled } = useNotifications()
  if (!list) return null
  return (
    <SectionCard title={t.settings} icon={Bell} description={t.hint}>
      <BackgroundAlerts />
      <ul className="flex flex-col gap-2">
        {Object.entries(t.kinds).map(([kind, label]) => (
          <li key={kind} className="flex items-center gap-2">
            <Checkbox
              id={`notify-${kind}`}
              checked={list.prefs[kind as NotificationKind]}
              onCheckedChange={(on) => void setEnabled(kind as NotificationKind, on === true)}
            />
            <Label htmlFor={`notify-${kind}`}>{label}</Label>
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
