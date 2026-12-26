import type { ReactNode } from 'react'
import { Button } from '@/shared/components/ui/button'
import { Skeleton } from '@/shared/components/ui/skeleton'
import { strings } from '@/shared/lib/strings'

interface PageShellProps {
  title: string
  subtitle: string
  actions?: ReactNode
  /** False while the first load is running. */
  ready: boolean
  error: string | null
  onRetry: () => void
  children: () => ReactNode
}

export function PageShell(props: PageShellProps) {
  const { title, subtitle, actions, ready, error, onRetry, children } = props
  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-4 p-4" aria-busy={!ready && !error}>
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">{title}</h1>
          <p className="text-sm text-muted-foreground">{subtitle}</p>
        </div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </header>
      {error && (
        <div role="alert" className="flex items-center gap-3 text-sm text-destructive">
          {error}
          <Button variant="outline" size="sm" onClick={onRetry}>
            {strings.retry}
          </Button>
        </div>
      )}
      {ready
        ? children()
        : !error && (
            <>
              <Skeleton className="h-32" />
              <Skeleton className="h-64" />
            </>
          )}
    </main>
  )
}
