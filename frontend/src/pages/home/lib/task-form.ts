import type { FormField, FormValues } from '@/shared/components/tool-form-dialog'
import { strings } from '@/shared/lib/strings'
import type { Task } from '@/shared/types/api'

/** The fields of the add and edit task forms, starting from `task` when editing. */
export function taskFields(task?: Task): FormField[] {
  return [
    {
      name: 'title',
      label: strings.forms.taskTitle,
      type: 'text',
      initial: task?.title ?? '',
      maxLength: 120,
      required: true,
    },
    ...(task
      ? [
          {
            name: 'date',
            label: strings.forms.taskDay,
            type: 'date',
            initial: task.date,
            required: true,
          } satisfies FormField,
        ]
      : []),
    {
      name: 'minutes',
      label: strings.forms.minutes,
      type: 'number',
      initial: task?.estimate_minutes ? String(task.estimate_minutes) : '',
      min: 5,
      max: 480,
    },
    {
      name: 'category',
      label: strings.forms.category,
      type: 'select',
      initial: task?.category ?? '',
      options: [
        { value: '', label: strings.forms.noCategory },
        ...Object.entries(strings.forms.categories).map(([value, label]) => ({ value, label })),
      ],
    },
    {
      name: 'top_three',
      label: strings.forms.topThree,
      type: 'checkbox',
      initial: task?.top_three ?? false,
    },
  ]
}

/**
 * task.update from the whole edit form: the backend changes only what differs. An emptied
 * estimate or "None" category is sent as 0 / "none", which removes it.
 */
export function taskUpdateArgs(task: Task, v: FormValues): Record<string, unknown> {
  return {
    task_ref: task.id,
    title: String(v.title),
    date: String(v.date),
    minutes: v.minutes ? Number(v.minutes) : 0,
    category: v.category ? String(v.category) : 'none',
    top_three: v.top_three === true,
  }
}
