import type { CSSProperties } from 'react'
import { Landmark, type SceneName } from '@/shared/components/scenery/landmarks'
import type { Phase, Weather } from '@/shared/lib/sky'
import { cn } from '@/shared/lib/utils'
import '@/shared/components/scenery/scenery.css'

interface SceneryProps {
  scene: SceneName
  phase: Phase
  weather: Weather
}

/** A repeatable spread from 0 to 1, so particles don't jump around between renders. */
function spread(i: number, salt: number): number {
  const x = Math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
  return x - Math.floor(x)
}

const range = (n: number) => Array.from({ length: n }, (_, i) => i)
const percent = (n: number) => `${(n * 100).toFixed(2)}%`

// [x, y, size, kind, leaf]
const TREES: [number, number, number, 'round' | 'pine', string][] = [
  [70, 168, 1.1, 'pine', 'leaf-a'],
  [190, 180, 0.8, 'round', 'leaf-b'],
  [300, 165, 1, 'round', 'leaf-c'],
  [410, 182, 0.7, 'pine', 'leaf-b'],
  [505, 170, 0.9, 'round', 'leaf-a'],
  [565, 186, 0.6, 'pine', 'leaf-c'],
  [930, 172, 1, 'round', 'leaf-b'],
  [1010, 184, 0.75, 'pine', 'leaf-a'],
  [1085, 162, 1.1, 'round', 'leaf-c'],
  [1150, 180, 0.9, 'pine', 'leaf-b'],
]

function Land({ scene }: { scene: SceneName }) {
  return (
    <svg
      viewBox="0 0 1200 220"
      preserveAspectRatio="xMidYMax slice"
      className="absolute inset-x-0 bottom-0 h-44 w-full overflow-visible md:h-52"
    >
      <path
        className="hill hill-1"
        d="M-10 108 C150 78 300 132 470 112 S760 76 930 106 S1110 128 1210 96 V230 H-10Z"
      />
      <g transform={`translate(760 ${scene === 'goals' ? 128 : 134})`}>
        <g className={scene === 'home' ? undefined : 'landmark'}>
          <Landmark scene={scene} />
        </g>
      </g>
      <path
        className="hill hill-2"
        d="M-10 148 C180 118 330 166 520 146 S830 122 990 150 S1150 160 1210 140 V230 H-10Z"
      />
      {TREES.map(([x, y, size, kind, leaf], i) => (
        <g key={x} transform={`translate(${x} ${y}) scale(${size})`}>
          <g className="sway" style={{ animationDelay: `-${i * 0.7}s` }}>
            <path className="ink" d="M0 4 V-16" />
            {kind === 'round' ? (
              <ellipse className={leaf} cy="-34" rx="13" ry="22" />
            ) : (
              <path className={leaf} d="M0 -58 L16 -10 H-16 Z" />
            )}
          </g>
        </g>
      ))}
      <g className="ripple">
        <path
          className="hill hill-3"
          d="M-30 182 C140 162 300 200 480 182 S790 166 960 188 S1140 190 1230 176 V230 H-30Z"
        />
      </g>
      <g className="ripple" style={{ animationDelay: '-2s' }}>
        <path
          className="hill hill-4"
          d="M-30 206 C170 190 340 220 540 204 S860 196 1040 212 S1180 208 1230 202 V240 H-30Z"
        />
      </g>
    </svg>
  )
}

function Clouds({ weather }: { weather: Weather }) {
  const count = weather === 'clear' ? 2 : 6
  return range(count).map((i) => (
    <div
      key={i}
      className="drift absolute left-0 w-full"
      style={{
        top: percent(0.04 + spread(i, 1) * 0.3),
        animationDuration: `${70 + spread(i, 2) * 60}s`,
        animationDelay: `-${(i / count) * 100 + spread(i, 3) * 20}s`,
        opacity: 0.55 + spread(i, 4) * 0.35,
      }}
    >
      <svg viewBox="0 0 120 50" width={70 + spread(i, 5) * 90}>
        <path
          className="scenery-cloud"
          d="M14 48 a14 14 0 0 1 4 -27 a22 22 0 0 1 40 -9 a18 18 0 0 1 32 8 a15 15 0 0 1 14 28 Z"
        />
      </svg>
    </div>
  ))
}

function Falling({ weather }: { weather: Weather }) {
  if (weather !== 'rain' && weather !== 'snow') return null
  const rain = weather === 'rain'
  return range(rain ? 70 : 55).map((i) => {
    const size = 2 + spread(i, 9) * 4
    const seconds = rain ? 0.8 + spread(i, 7) * 0.6 : 6 + spread(i, 7) * 7
    const style: CSSProperties = {
      left: percent(spread(i, 6)),
      animationDuration: `${seconds}s`,
      animationDelay: `-${spread(i, 8) * seconds}s`,
      opacity: 0.45 + spread(i, 10) * 0.5,
    }
    return (
      <div key={i} className="fall pointer-events-none absolute inset-y-0 w-0" style={style}>
        {rain ? (
          <span className="scenery-drop block" />
        ) : (
          <span className="scenery-flake block" style={{ width: size, height: size }} />
        )}
      </div>
    )
  })
}

/** High by day; half behind the hills while it rises or sets. */
function sunSpot(phase: Phase, home: boolean): string {
  if (phase === 'dawn') {
    return cn('rising bottom-[68px] md:bottom-[86px]', home ? 'left-[46%]' : 'left-[36%]')
  }
  if (phase === 'dusk') {
    return cn('setting bottom-[68px] md:bottom-[86px]', home ? 'left-[55%]' : 'left-[50%]')
  }
  return cn('top-[7%] left-[72%]', home ? 'md:left-[60%]' : 'md:top-[18%] md:left-[43%]')
}

/** The animated sky and land behind every page banner. Purely decorative. */
export function Scenery({ scene, phase, weather }: SceneryProps) {
  const fair = weather === 'clear' || weather === 'cloudy'
  const night = phase === 'night'
  return (
    <div
      className="scenery absolute inset-0 -z-10 overflow-hidden"
      data-phase={phase}
      data-weather={weather}
      aria-hidden="true"
    >
      {night &&
        fair &&
        range(40).map((i) => (
          <span
            key={i}
            className="scenery-star absolute rounded-full"
            style={{
              left: percent(spread(i, 11)),
              top: percent(spread(i, 12) * 0.6),
              width: 1 + spread(i, 13) * 2,
              height: 1 + spread(i, 13) * 2,
              animationDelay: `-${spread(i, 14) * 3}s`,
            }}
          />
        ))}
      {fair && (
        <div className={cn('absolute', sunSpot(phase, scene === 'home'))}>
          {night ? (
            <div className="scenery-moon size-11 rounded-full" />
          ) : (
            <>
              <div className="scenery-rays absolute -inset-9 rounded-full" />
              <div className="scenery-sun relative size-12 rounded-full" />
            </>
          )}
        </div>
      )}
      <Clouds weather={weather} />
      <div className="scenery-veil absolute inset-0" />
      {fair && !night && (
        <div className="fly absolute top-[44%] left-0 w-full" style={{ animationDelay: '-14s' }}>
          <svg viewBox="0 0 60 30" width="60" className="overflow-visible">
            {[
              [4, 8],
              [24, 2],
              [34, 18],
            ].map(([x, y]) => (
              <g key={x} transform={`translate(${x} ${y})`}>
                <path
                  className="ink flutter"
                  d="M0 0 q5 -6 9 0 q4 -6 9 0"
                  style={{ strokeWidth: 2 }}
                />
              </g>
            ))}
          </svg>
        </div>
      )}
      {weather === 'clear' && (phase === 'dawn' || phase === 'day') && (
        <div
          className="float absolute top-[10%] hidden md:block"
          style={{ left: scene === 'home' ? '46%' : '76%' }}
        >
          <svg viewBox="0 0 40 60" width="34">
            <path className="roof" d="M20 2 C-6 2 0 34 15 44 H25 C40 34 46 2 20 2Z" />
            <path className="wall" d="M20 2 C10 10 10 34 17 44 H23 C30 34 30 10 20 2Z" />
            <path className="ink" d="M15 44 L17 51 M25 44 L23 51" style={{ strokeWidth: 1 }} />
            <rect className="wood" x="15" y="50" width="10" height="8" rx="2" />
          </svg>
        </div>
      )}
      <Land scene={scene} />
      <Falling weather={weather} />
      <div className="scenery-scrim absolute inset-0" />
    </div>
  )
}
