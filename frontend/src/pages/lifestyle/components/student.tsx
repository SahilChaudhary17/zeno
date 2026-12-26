import { BookMarked, CalendarDays, GraduationCap, NotebookPen } from 'lucide-react'
import { Grades } from '@/pages/lifestyle/components/grades'
import { StudyTimer } from '@/pages/lifestyle/components/study-timer'
import { SubjectCard } from '@/pages/lifestyle/components/subject-card'
import { CheckList } from '@/shared/components/check-list'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { addDays, formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { LifestylePage, Subject } from '@/shared/types/planner'

interface StudentProps {
  data: LifestylePage
  locale: string
}

const t = strings.student

/** Seven days, one subject each: sooner exams and lower readiness weigh more. */
function studyPlan(subjects: Subject[], today: string) {
  const open = subjects.filter((s) => s.days_left !== null && s.days_left > 0)
  const given: Record<number, number> = {}
  return Array.from({ length: 7 }, (_, offset) => {
    const due = open.filter((s) => s.days_left! > offset)
    const weight = (s: Subject) => (110 - s.readiness) / s.days_left! / (1 + (given[s.id] ?? 0))
    const best = [...due].sort((a, b) => weight(b) - weight(a))[0]
    if (best) given[best.id] = (given[best.id] ?? 0) + 1
    return { date: addDays(today, offset), name: best?.name }
  }).filter((d) => d.name)
}

export function Student({ data, locale }: StudentProps) {
  const weekday = (i: number) => formatDate(`2024-01-0${i + 1}`, locale, { weekday: 'long' })
  const plan = studyPlan(data.subjects, data.today)
  const classes = data.subjects
    .filter((s) => s.weekday !== null)
    .sort((a, b) => a.weekday! - b.weekday!)
  const subjectName = (id: number | null) => data.subjects.find((s) => s.id === id)?.name

  return (
    <div className="grid items-start gap-4 lg:grid-cols-2">
      <SectionCard
        title={t.subjects}
        icon={GraduationCap}
        className="lg:row-span-2"
        action={
          <ToolFormDialog
            trigger={<Button size="sm">{t.addSubject}</Button>}
            title={t.addSubject}
            fields={[
              { name: 'name', label: t.subject, type: 'text', required: true, maxLength: 60 },
              { name: 'exam', label: t.exam, type: 'date' },
              {
                name: 'weekday',
                label: t.classDay,
                type: 'select',
                initial: '',
                options: [
                  { value: '', label: t.none },
                  ...Array.from({ length: 7 }, (_, i) => ({
                    value: String(i),
                    label: weekday(i),
                  })),
                ],
              },
              { name: 'time', label: t.classTime, type: 'time' },
            ]}
            build={(v) => ({
              tool: 'subject.add',
              args: {
                name: v.name,
                exam_date: v.exam || null,
                weekday: v.weekday === '' ? null : Number(v.weekday),
                class_time: v.time || null,
              },
            })}
          />
        }
      >
        {data.subjects.length === 0 && <EmptyHint text={t.noSubjects} />}
        {data.subjects.map((subject) => (
          <SubjectCard key={subject.id} subject={subject} />
        ))}
      </SectionCard>
      <StudyTimer today={data.today} />
      <SectionCard title={t.homework} icon={NotebookPen}>
        {data.subjects.length === 0 ? (
          <EmptyHint text={t.noSubjects} />
        ) : (
          <CheckList
            target={{ list: 'homework' }}
            items={data.homework}
            addLabel={t.addHomework}
            empty={t.noHomework}
            note={(item) => subjectName(item.subject_id)}
          />
        )}
      </SectionCard>
      <SectionCard title={t.plan} icon={CalendarDays} description={t.planHint}>
        {plan.length === 0 && <EmptyHint text={t.noPlan} />}
        <ul className="flex flex-col gap-1 text-sm">
          {plan.map((d) => (
            <li key={d.date} className="flex gap-3">
              <span className="w-20 text-muted-foreground">
                {formatDate(d.date, locale, { weekday: 'short', day: 'numeric' })}
              </span>
              {d.name}
            </li>
          ))}
        </ul>
      </SectionCard>
      <SectionCard title={t.timetable} icon={BookMarked}>
        {classes.length === 0 && <EmptyHint text={t.noClasses} />}
        <ul className="flex flex-col gap-1 text-sm">
          {classes.map((s) => (
            <li key={s.id} className="flex gap-3">
              <span className="w-24 text-muted-foreground">{weekday(s.weekday!)}</span>
              <span className="tabular-nums">{s.class_time}</span>
              {s.name}
            </li>
          ))}
        </ul>
      </SectionCard>
      <Grades />
    </div>
  )
}
