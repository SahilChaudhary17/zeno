import { CloudSun } from 'lucide-react'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/shared/components/ui/dropdown-menu'
import { useSky } from '@/shared/hooks/use-sky'
import type { Phase, Weather } from '@/shared/lib/sky'
import { strings } from '@/shared/lib/strings'

const t = strings.sky
const WEATHERS: Weather[] = ['clear', 'cloudy', 'rain', 'snow']
const PHASES: Phase[] = ['dawn', 'day', 'dusk', 'night']

/** Switches the banners between the live sky and a chosen weather or time of day. */
export function SkyPicker({ className }: { className?: string }) {
  const { choice, choose, locate } = useSky()
  const live = !choice.weather && !choice.phase
  const current = [
    choice.weather && t.names[choice.weather],
    choice.phase && t.phases[choice.phase],
  ]
    .filter(Boolean)
    .join(', ')

  return (
    <div className={className}>
      <DropdownMenu>
        <DropdownMenuTrigger className="flex items-center gap-1.5 rounded-full bg-background/85 px-3 py-1.5 text-xs font-medium text-foreground backdrop-blur-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
          <CloudSun className="size-3.5" aria-hidden="true" />
          {t.button(live ? t.live : current)}
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuLabel>{t.weather}</DropdownMenuLabel>
          <DropdownMenuRadioGroup
            value={choice.weather ?? 'live'}
            onValueChange={(value) => {
              if (value === 'live') locate() // asks for the location the first time
              choose({ weather: value === 'live' ? null : (value as Weather) })
            }}
          >
            <DropdownMenuRadioItem value="live">{t.live}</DropdownMenuRadioItem>
            {WEATHERS.map((weather) => (
              <DropdownMenuRadioItem key={weather} value={weather}>
                {t.names[weather]}
              </DropdownMenuRadioItem>
            ))}
          </DropdownMenuRadioGroup>
          <DropdownMenuSeparator />
          <DropdownMenuLabel>{t.time}</DropdownMenuLabel>
          <DropdownMenuRadioGroup
            value={choice.phase ?? 'live'}
            onValueChange={(value) => choose({ phase: value === 'live' ? null : (value as Phase) })}
          >
            <DropdownMenuRadioItem value="live">{t.live}</DropdownMenuRadioItem>
            {PHASES.map((phase) => (
              <DropdownMenuRadioItem key={phase} value={phase}>
                {t.phases[phase]}
              </DropdownMenuRadioItem>
            ))}
          </DropdownMenuRadioGroup>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  )
}
