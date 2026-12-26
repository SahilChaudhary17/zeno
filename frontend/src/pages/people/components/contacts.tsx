import { Users } from 'lucide-react'
import { PersonCard } from '@/pages/people/components/person-card'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { strings } from '@/shared/lib/strings'
import type { PeoplePage } from '@/shared/types/planner'

interface ContactsProps {
  data: PeoplePage
}

const t = strings.people

export function Contacts({ data }: ContactsProps) {
  return (
    <SectionCard
      title={t.people}
      icon={Users}
      className="lg:row-span-2"
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.add}</Button>}
          title={t.add}
          fields={[
            { name: 'name', label: t.name, type: 'text', required: true, maxLength: 60 },
            { name: 'relation', label: t.relation, type: 'text', maxLength: 40 },
            { name: 'birthday', label: t.birthday, type: 'date' },
            { name: 'every', label: t.callEvery, type: 'number', min: 1, max: 365 },
          ]}
          build={(v) => ({
            tool: 'person.add',
            args: {
              name: v.name,
              relation: v.relation || null,
              birthday: v.birthday || null,
              call_every_days: v.every ? Number(v.every) : null,
            },
          })}
        />
      }
    >
      {data.people.length === 0 && <EmptyHint text={t.none} />}
      {data.people.map((person) => (
        <PersonCard key={person.id} person={person} />
      ))}
    </SectionCard>
  )
}
