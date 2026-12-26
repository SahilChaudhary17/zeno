import { DeleteButton } from '@/shared/components/delete-button'
import { CheckList } from '@/shared/components/check-list'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import type { Person } from '@/shared/types/planner'

interface PersonCardProps {
  person: Person
}

const t = strings.people

export function PersonCard({ person }: PersonCardProps) {
  const { run, pending } = useTool()
  const facts = [
    person.relation,
    person.birthday_in !== null && t.birthdayIn(person.birthday_in),
    t.lastCall(person.days_since_call),
  ].filter(Boolean)

  return (
    <article className="flex flex-col gap-2 rounded-xl border p-3">
      <div className="flex items-center gap-2">
        <span
          aria-hidden="true"
          className="flex size-9 items-center justify-center rounded-full bg-primary/15 font-semibold"
        >
          {person.name.slice(0, 1).toUpperCase()}
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="font-medium">{person.name}</h3>
          <p className="text-xs text-muted-foreground">{facts.join(' · ')}</p>
        </div>
        {person.call_due && <Badge variant="destructive">{t.due}</Badge>}
        <DeleteButton name={person.name} tool="person.delete" args={{ person_ref: person.id }} />
      </div>
      <div className="flex gap-2">
        <Button
          size="sm"
          variant="outline"
          disabled={pending || person.days_since_call === 0}
          onClick={() => void run('person.called', { person_ref: person.id })}
        >
          {t.called}
        </Button>
        <ToolFormDialog
          trigger={
            <Button size="sm" variant="ghost" aria-label={t.edit(person.name)}>
              {t.editShort}
            </Button>
          }
          title={t.edit(person.name)}
          fields={[
            { name: 'name', label: t.name, type: 'text', initial: person.name },
            { name: 'relation', label: t.relation, type: 'text', initial: person.relation ?? '' },
            { name: 'birthday', label: t.birthday, type: 'date', initial: person.birthday ?? '' },
            {
              name: 'every',
              label: t.callEvery,
              type: 'number',
              initial: String(person.call_every_days ?? ''),
              min: 1,
              max: 365,
            },
          ]}
          build={(v) => ({
            tool: 'person.update',
            args: {
              person_ref: person.id,
              name: v.name || null,
              relation: v.relation || null,
              birthday: v.birthday || null,
              call_every_days: v.every ? Number(v.every) : null,
            },
          })}
        />
      </div>
      <details className="text-sm">
        <summary className="cursor-pointer">
          {t.gifts} ({person.gifts.filter((g) => !g.done).length})
        </summary>
        <div className="mt-2">
          <CheckList
            target={{ list: 'gift', person_ref: person.id }}
            items={person.gifts}
            addLabel={t.addGift}
            empty={t.noGifts}
          />
        </div>
      </details>
    </article>
  )
}
