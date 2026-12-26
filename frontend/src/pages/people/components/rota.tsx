import { RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import type { PeoplePage } from '@/shared/types/planner'

interface RotaProps {
  data: PeoplePage
}

const t = strings.people

export function Rota({ data }: RotaProps) {
  const { run, pending } = useTool()
  const [title, setTitle] = useState('')
  const [who, setWho] = useState<number[]>([])
  const name = (id: number) => data.people.find((p) => p.id === id)?.name ?? '?'
  const board = [...data.people].sort(
    (a, b) => (data.jobs_this_week[b.id] ?? 0) - (data.jobs_this_week[a.id] ?? 0),
  )

  return (
    <SectionCard title={t.rota} icon={RefreshCw}>
      {data.chores.length === 0 && <EmptyHint text={t.noChores} />}
      <ul className="flex flex-col gap-2">
        {data.chores.map((chore) => (
          <li key={chore.id} className="flex items-center gap-2 text-sm">
            <div className="min-w-0 flex-1">
              <p className="font-medium">{chore.title}</p>
              <p className="text-xs text-muted-foreground">
                {t.turn(name(chore.member_ids[chore.turn % chore.member_ids.length]))}
              </p>
            </div>
            <Button
              size="sm"
              variant="outline"
              disabled={pending}
              onClick={() => void run('chore.pass', { chore_ref: chore.id })}
            >
              {t.pass}
            </Button>
            <DeleteButton name={chore.title} tool="chore.delete" args={{ chore_ref: chore.id }} />
          </li>
        ))}
      </ul>
      {data.people.length > 0 && (
        <form
          className="flex flex-col gap-2 rounded-lg border p-3"
          onSubmit={async (e) => {
            e.preventDefault()
            if (await run('chore.add', { title, person_refs: who })) {
              setTitle('')
              setWho([])
            }
          }}
        >
          <Input
            aria-label={t.addChore}
            placeholder={t.addChore}
            maxLength={80}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <fieldset className="flex flex-wrap gap-3">
            <legend className="mb-1 text-xs text-muted-foreground">{t.who}</legend>
            {data.people.map((p) => (
              <div key={p.id} className="flex items-center gap-1">
                <Checkbox
                  id={`rota-${p.id}`}
                  checked={who.includes(p.id)}
                  onCheckedChange={(on) =>
                    setWho(on === true ? [...who, p.id] : who.filter((i) => i !== p.id))
                  }
                />
                <Label htmlFor={`rota-${p.id}`}>{p.name}</Label>
              </div>
            ))}
          </fieldset>
          <Button
            type="submit"
            size="sm"
            className="self-start"
            disabled={pending || !title.trim() || !who.length}
          >
            {t.addChore}
          </Button>
        </form>
      )}
      <h3 className="text-sm font-medium">{t.leaderboard}</h3>
      <ol className="flex flex-col gap-1 text-sm">
        {board.map((p) => (
          <li key={p.id} className="flex justify-between">
            <span>{p.name}</span>
            <span className="text-muted-foreground">{t.jobs(data.jobs_this_week[p.id] ?? 0)}</span>
          </li>
        ))}
      </ol>
    </SectionCard>
  )
}
