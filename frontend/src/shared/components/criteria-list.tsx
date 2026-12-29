import { Check, Circle, X } from 'lucide-react'
import { PASSWORD_RULES } from '@/shared/lib/password'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'

const t = strings.passwordRules

export interface Criterion {
  id: string
  label: string
  met: boolean
}

interface CriteriaListProps {
  items: Criterion[]
  /** Nothing typed yet: listed, but not marked as wrong. */
  idle: boolean
  id?: string
  className?: string
}

/** A checklist that turns green or red as the user types. */
export function CriteriaList({ items, idle, id, className }: CriteriaListProps) {
  return (
    <ul
      id={id}
      className={cn('grid grid-cols-2 gap-x-3 gap-y-0.5 text-xs', className)}
      aria-live="polite"
    >
      {items.map(({ id: key, label, met }) => {
        const Icon = idle ? Circle : met ? Check : X
        return (
          <li
            key={key}
            className={cn(
              'flex items-center gap-1.5',
              idle ? 'text-muted-foreground' : met ? 'text-success' : 'text-destructive',
            )}
          >
            <Icon className="size-3.5 shrink-0" aria-hidden="true" />
            {label}
            {!idle && <span className="sr-only">{met ? t.met : t.notMet}</span>}
          </li>
        )
      })}
    </ul>
  )
}

/** What a new password needs and, with `repeat`, whether it was typed the same twice. */
export function PasswordCriteria({ password, repeat }: { password: string; repeat?: string }) {
  const items: Criterion[] = PASSWORD_RULES.map((rule) => ({
    id: rule.id,
    label: t[rule.id],
    met: rule.met(password),
  }))
  if (repeat !== undefined) {
    items.push({ id: 'match', label: t.match, met: !!repeat && repeat === password })
  }
  return <CriteriaList items={items} idle={!password} />
}
