import {
  Cloud,
  CloudRain,
  CloudSnow,
  Clock,
  MoonStar,
  Sun,
  Sunrise,
  Sunset,
  type LucideIcon,
} from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/shared/components/ui/dropdown-menu'
import { PHASES, setSky, useSky, WEATHERS, type Phase, type Weather } from '@/shared/lib/sky'
import { strings } from '@/shared/lib/strings'

const PHASE_ICONS: Record<Phase, LucideIcon> = {
  dawn: Sunrise,
  day: Sun,
  dusk: Sunset,
  night: MoonStar,
}
const WEATHER_ICONS: Record<Weather, LucideIcon> = {
  clear: Sun,
  cloudy: Cloud,
  rain: CloudRain,
  snow: CloudSnow,
}

/** Changes the sky behind every banner. `phase` is the one on screen now. */
export function SkyPicker({ phase }: { phase: Phase }) {
  const sky = useSky()
  const Time = PHASE_ICONS[phase]
  const Condition = WEATHER_ICONS[sky.weather]
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="sm"
          aria-label={strings.sky.change}
          className="rounded-full bg-on-scene/15 text-on-scene backdrop-blur-md hover:bg-on-scene/25 hover:text-on-scene aria-expanded:bg-on-scene/25 aria-expanded:text-on-scene"
        >
          <Time />
          {sky.weather !== 'clear' && <Condition />}
          {strings.sky.phase[phase]}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-44">
        <DropdownMenuLabel>{strings.sky.time}</DropdownMenuLabel>
        <DropdownMenuRadioGroup
          value={sky.phase ?? 'auto'}
          onValueChange={(value) => setSky({ phase: PHASES.find((p) => p === value) ?? null })}
        >
          <DropdownMenuRadioItem value="auto">
            <Clock />
            {strings.sky.auto}
          </DropdownMenuRadioItem>
          {PHASES.map((name) => {
            const Icon = PHASE_ICONS[name]
            return (
              <DropdownMenuRadioItem key={name} value={name}>
                <Icon />
                {strings.sky.phase[name]}
              </DropdownMenuRadioItem>
            )
          })}
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuLabel>{strings.sky.weather}</DropdownMenuLabel>
        <DropdownMenuRadioGroup
          value={sky.weather}
          onValueChange={(value) => setSky({ weather: WEATHERS.find((w) => w === value) })}
        >
          {WEATHERS.map((name) => {
            const Icon = WEATHER_ICONS[name]
            return (
              <DropdownMenuRadioItem key={name} value={name}>
                <Icon />
                {strings.sky.names[name]}
              </DropdownMenuRadioItem>
            )
          })}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
