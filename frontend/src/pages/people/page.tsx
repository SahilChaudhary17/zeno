import { ListTodo, ShoppingBasket } from 'lucide-react'
import { Contacts } from '@/pages/people/components/contacts'
import { Plants } from '@/pages/people/components/plants'
import { Rota } from '@/pages/people/components/rota'
import { Wheel } from '@/pages/people/components/wheel'
import { CheckList } from '@/shared/components/check-list'
import { PageShell } from '@/shared/components/page-shell'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { PeoplePage } from '@/shared/types/planner'

const t = strings.people

export default function PeoplePageView() {
  const { data, error, refresh } = usePage<PeoplePage>('/pages/people')
  const name = (id: number | null) => data?.people.find((p) => p.id === id)?.name

  return (
    <PageShell
      scene="people"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
    >
      {() =>
        data && (
          <div className="grid items-start gap-4 lg:grid-cols-2">
            <Contacts data={data} />
            <Rota data={data} />
            <SectionCard
              title={t.chores}
              icon={ListTodo}
              action={
                <ToolFormDialog
                  trigger={
                    <Button size="sm" variant="outline">
                      {t.addAssigned}
                    </Button>
                  }
                  title={t.addAssigned}
                  fields={[
                    { name: 'text', label: t.chore, type: 'text', required: true, maxLength: 120 },
                    {
                      name: 'person',
                      label: t.assignee,
                      type: 'select',
                      initial: '',
                      options: [
                        { value: '', label: t.anyone },
                        ...data.people.map((p) => ({ value: String(p.id), label: p.name })),
                      ],
                    },
                  ]}
                  build={(v) => ({
                    tool: 'list.add',
                    args: {
                      list: 'chores',
                      text: v.text,
                      person_ref: v.person ? Number(v.person) : null,
                    },
                  })}
                />
              }
            >
              <CheckList
                target={{ list: 'chores' }}
                items={data.lists.chores}
                addLabel={t.addChoreItem}
                empty={t.emptyList}
                note={(item) => name(item.person_id)}
              />
            </SectionCard>
            <SectionCard title={t.groceries} icon={ShoppingBasket}>
              <CheckList
                target={{ list: 'groceries' }}
                items={data.lists.groceries}
                addLabel={t.addGrocery}
                empty={t.emptyList}
              />
            </SectionCard>
            <Plants data={data} />
            <Wheel data={data} />
          </div>
        )
      }
    </PageShell>
  )
}
