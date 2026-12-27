import type { ReactNode } from 'react'
import type { SceneName } from '@/shared/components/scenery/landmarks'
import { PageBanner } from '@/shared/components/scenery/page-banner'
import { Button } from '@/shared/components/ui/button'
import { Skeleton } from '@/shared/components/ui/skeleton'
import { strings } from '@/shared/lib/strings'

interface PageShellProps {
  scene: SceneName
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
  const { scene, title, subtitle, actions, ready, error, onRetry, children } = props
  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-4 p-4" aria-busy={!ready && !error}>
      <PageBanner scene={scene} title={title} subtitle={subtitle} actions={actions} />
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
