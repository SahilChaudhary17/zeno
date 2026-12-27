import type { ReactNode } from 'react'
import type { SceneName } from '@/shared/components/scenery/landmarks'
import { Scenery } from '@/shared/components/scenery/scenery'
import { SkyPicker } from '@/shared/components/scenery/sky-picker'
import { useNow } from '@/shared/hooks/use-now'
import { phaseAt, useSky } from '@/shared/lib/sky'

interface PageBannerProps {
  scene: SceneName
  title: string
  subtitle: string
  actions?: ReactNode
}

export function PageBanner({ scene, title, subtitle, actions }: PageBannerProps) {
  const sky = useSky()
  const now = useNow(60_000)
  const phase = sky.phase ?? phaseAt(now.getHours() * 60 + now.getMinutes())
  return (
    <header className="relative isolate flex min-h-60 flex-col justify-between gap-4 overflow-hidden rounded-3xl p-6 text-on-scene md:min-h-64 md:p-8">
      <Scenery scene={scene} phase={phase} weather={sky.weather} />
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="drop-shadow-md">
          <h1 className="font-display text-5xl md:text-6xl">{title}</h1>
          <p className="mt-2 text-sm font-medium">{subtitle}</p>
        </div>
        <SkyPicker phase={phase} />
      </div>
      {actions && (
        <div className="flex flex-wrap gap-2 self-end rounded-2xl bg-background/85 p-1.5 text-foreground backdrop-blur-md">
          {actions}
        </div>
      )}
    </header>
  )
}
