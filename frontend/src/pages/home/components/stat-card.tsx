import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button } from '@/shared/components/ui/button'
import { Card } from '@/shared/components/ui/card'
import { Progress } from '@/shared/components/ui/progress'

interface StatCardProps {
  label: string
  icon: LucideIcon
  value: string
  detail: string
  hint: string
  share: number
  quickAdd?: string
  onQuickAdd?: () => void
  quickAddDisabled?: boolean
  action?: ReactNode
}

export function StatCard({
  label,
  icon: Icon,
  value,
  detail,
  hint,
  share,
  quickAdd,
  onQuickAdd,
  quickAddDisabled,
  action,
}: StatCardProps) {
  return (
    <Card className="min-w-0 flex-1 basis-36 gap-2 p-4 md:basis-40">
      <div className="flex items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 text-sm font-medium">
          <Icon className="size-4 text-muted-foreground" />
          {label}
        </h2>
        <div className="flex items-center gap-1">
          {action}
          {quickAdd && (
            <Button
              variant="outline"
              size="sm"
              className="h-7 rounded-full px-2"
              disabled={quickAddDisabled}
              onClick={onQuickAdd}
              aria-label={`${label} ${quickAdd}`}
            >
              {quickAdd}
            </Button>
          )}
        </div>
      </div>
      <p className="flex flex-wrap items-baseline gap-1">
        <span className="text-2xl font-semibold">{value}</span>
        <span className="text-xs text-muted-foreground">{detail}</span>
      </p>
      <p className="h-4 truncate text-xs text-muted-foreground">{hint}</p>
      <Progress
        value={Math.min(Math.max(share, 0), 1) * 100}
        aria-label={label}
        className="h-1.5"
      />
    </Card>
  )
}
