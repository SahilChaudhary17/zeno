import { DeleteButton } from '@/shared/components/delete-button'
import { FlipCards } from '@/shared/components/flip-cards'
import { Progress } from '@/shared/components/ui/progress'
import { strings } from '@/shared/lib/strings'
import type { Subject } from '@/shared/types/planner'

interface SubjectCardProps {
  subject: Subject
}

const t = strings.student

export function SubjectCard({ subject }: SubjectCardProps) {
  return (
    <article className="flex flex-col gap-2 rounded-xl border p-3">
      <div className="flex items-center gap-2">
        <h3 className="flex-1 font-medium">{subject.name}</h3>
        <span className="text-xs text-muted-foreground">
          {subject.days_left !== null && `${t.examIn(subject.days_left)} · `}
          {t.ready(subject.readiness)}
        </span>
        <DeleteButton
          name={subject.name}
          tool="subject.delete"
          args={{ subject_ref: subject.id }}
        />
      </div>
      <Progress value={subject.readiness} />
      <details className="text-sm">
        <summary className="cursor-pointer">
          {t.cards} ({subject.cards.length})
        </summary>
        <div className="mt-2">
          <FlipCards cards={subject.cards} target={{ deck: 'study', subject_ref: subject.id }} />
        </div>
      </details>
    </article>
  )
}
