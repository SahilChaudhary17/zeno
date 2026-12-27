import type { ReactNode } from 'react'

export type SceneName =
  | 'home'
  | 'calendar'
  | 'goals'
  | 'health'
  | 'wallet'
  | 'people'
  | 'reading'
  | 'journal'
  | 'review'
  | 'settings'
  | 'lifestyle'

// Each landmark is drawn around x = 0 with its feet on y = 0.

function Cottage() {
  return (
    <>
      {[0, 1.5, 3].map((delay) => (
        <circle
          key={delay}
          className="puff"
          cx="24"
          cy="-86"
          r="6"
          style={{ animationDelay: `${delay}s` }}
        />
      ))}
      <rect className="wood" x="18" y="-82" width="12" height="28" />
      <rect className="wall" x="-40" y="-48" width="80" height="48" rx="2" />
      <path className="roof" d="M-52 -46 L0 -86 L52 -46 Z" />
      <path className="wood" d="M-9 0 V-22 a9 9 0 0 1 18 0 V0 Z" />
      <rect className="win" x="-31" y="-36" width="14" height="14" rx="2" />
      <rect className="win" x="17" y="-36" width="14" height="14" rx="2" />
      <g transform="translate(84 -124)">
        <g className="bob">
          <path className="leaf-a" d="M0 -20 L14 0 L0 24 L-14 0 Z" />
          <path className="line" d="M0 -20 V24 M-14 0 H14" />
          <path className="ink" d="M0 24 q-6 26 -20 40 t-24 40" />
        </g>
      </g>
    </>
  )
}

function ClockTower() {
  return (
    <>
      <rect className="wall" x="-24" y="-100" width="48" height="100" />
      <path className="roof" d="M-32 -98 L0 -138 L32 -98 Z" />
      <circle className="wood" cx="0" cy="-72" r="17" />
      <circle className="wall" cx="0" cy="-72" r="13" />
      <g transform="translate(0 -72)">
        {/* The unseen circle keeps each hand turning about the middle of the face. */}
        <g className="spin">
          <circle r="11" fill="none" />
          <path className="ink" d="M0 0 V-10" />
        </g>
        <g className="spin" style={{ animationDuration: '108s' }}>
          <circle r="11" fill="none" />
          <path className="ink" d="M0 0 H7" />
        </g>
      </g>
      <rect className="win" x="-8" y="-38" width="16" height="22" rx="8" />
      <rect className="wall" x="-82" y="-36" width="42" height="36" />
      <path className="leaf-c" d="M-88 -34 L-61 -58 L-34 -34 Z" />
      <rect className="win" x="-68" y="-25" width="13" height="13" />
      <rect className="wall" x="40" y="-44" width="46" height="44" />
      <path className="leaf-b" d="M34 -42 L63 -68 L92 -42 Z" />
      <rect className="win" x="56" y="-31" width="13" height="13" />
    </>
  )
}

function Peaks() {
  return (
    <>
      <path className="hill-4" d="M-150 12 L-52 -112 L42 12 Z" />
      <path className="snowcap" d="M-76 -82 L-52 -112 L-29 -82 l-11 -6 l-11 9 l-12 -8 Z" />
      <path className="hill-3" d="M-46 12 L52 -142 L156 12 Z" />
      <path className="snowcap" d="M26 -101 L52 -142 L80 -100 l-14 -8 l-13 11 l-13 -10 Z" />
      <path className="ink" d="M52 -142 V-180" />
      <g transform="translate(52 -180)">
        <g className="flutter" style={{ transformOrigin: 'left center' }}>
          <path className="leaf-a" d="M0 0 L38 9 L0 20 Z" />
        </g>
      </g>
    </>
  )
}

function Cyclist() {
  return (
    <g transform="translate(0 -18)">
      <g className="ride">
        {[-22, 22].map((x) => (
          <g key={x} transform={`translate(${x} 0)`}>
            <g className="spin" style={{ animationDuration: '1.4s' }}>
              <circle className="ink" r="16" />
              <path className="ink" d="M-16 0 H16 M0 -16 V16" style={{ strokeWidth: 1.5 }} />
            </g>
          </g>
        ))}
        <path className="ink" d="M-22 0 L-6 -22 H14 L22 0 M-6 -22 L2 0 L14 -22 L11 -30 h9" />
        <path className="ink" d="M2 0 L-4 -14 L-9 -23" />
        <path className="line" d="M-9 -26 L3 -46 L17 -31" style={{ strokeWidth: 8 }} />
        <circle className="wall" cx="7" cy="-58" r="8" />
        <path className="leaf-a" d="M-1 -60 a8 8 0 0 1 16 0 Z" />
      </g>
    </g>
  )
}

function Stall() {
  return (
    <>
      <path className="ink" d="M-58 0 V-72 M58 0 V-72" style={{ strokeWidth: 5 }} />
      <rect className="wood" x="-62" y="-30" width="124" height="30" rx="3" />
      {[-44, -22, 0, 22, 44].map((x) => (
        <circle key={x} className={x % 44 ? 'leaf-c' : 'leaf-a'} cx={x} cy="-37" r="9" />
      ))}
      <path className="wall" d="M-72 -70 L-56 -100 H56 L72 -70 Z" />
      {[-72, -24, 24].map((x) => (
        <path key={x} className="roof" d={`M${x} -70 h24 a12 12 0 0 1 -24 0 Z`} />
      ))}
      {[-48, 0, 48].map((x) => (
        <path key={x} className="wall" d={`M${x} -70 h24 a12 12 0 0 1 -24 0 Z`} />
      ))}
      <path className="roof" d="M-35 -100 H-7 L-24 -70 H-48 Z M21 -100 H49 L48 -70 H24 Z" />
      {[0, 1.6, 3.2].map((delay, i) => (
        <g key={delay} transform={`translate(${96 + i * 20} ${-18 - i * 8})`}>
          <g className="float" style={{ animationDelay: `-${delay}s` }}>
            <circle className="glow" r="10" />
            <circle className="ink" r="6" style={{ strokeWidth: 2 }} />
          </g>
        </g>
      ))}
    </>
  )
}

function Swing() {
  return (
    <>
      <rect className="wood" x="-9" y="-92" width="18" height="92" rx="6" />
      <path className="ink" d="M0 -70 Q30 -82 60 -82" style={{ strokeWidth: 8 }} />
      <circle className="leaf-b" cx="-30" cy="-108" r="36" />
      <circle className="leaf-b" cx="12" cy="-132" r="42" />
      <circle className="leaf-b" cx="42" cy="-106" r="28" />
      <g transform="translate(48 -82)">
        <g className="swing">
          <path className="ink" d="M-11 0 V50 M11 0 V50" style={{ strokeWidth: 2 }} />
          <rect className="wood" x="-15" y="48" width="30" height="6" rx="2" />
          <path className="roof" d="M-7 48 L-4 30 H4 L7 48 Z" />
          <circle className="wall" cx="0" cy="24" r="7" />
        </g>
      </g>
      <path className="roof" d="M-108 0 L-96 -14 H-50 L-40 0 Z" />
      <rect className="leaf-c" x="-84" y="-26" width="18" height="13" rx="4" />
    </>
  )
}

function Books() {
  return (
    <>
      <rect className="leaf-b" x="-70" y="-22" width="128" height="22" rx="4" />
      <rect className="leaf-a" x="-56" y="-42" width="112" height="20" rx="4" />
      <rect className="leaf-c" x="-66" y="-64" width="108" height="22" rx="4" />
      <path className="line" d="M-54 -11 H34 M-42 -32 H40 M-52 -53 H24" />
      <circle className="glow bob" cx="-4" cy="-91" r="34" opacity="0.35" />
      <path className="ink" d="M-16 -108 q12 -18 24 0" />
      <rect className="wood" x="-20" y="-110" width="32" height="7" rx="2" />
      <rect className="win" x="-17" y="-103" width="26" height="31" />
      <path className="flame flicker" d="M-4 -78 q-10 -9 0 -20 q10 11 0 20 Z" />
      <rect className="wood" x="-20" y="-72" width="32" height="8" rx="2" />
    </>
  )
}

function Camp() {
  return (
    <>
      <path className="leaf-a" d="M-112 0 L-58 -78 L-4 0 Z" />
      <path className="roof" d="M-58 -78 L-4 0 H-36 Z" />
      <path className="wood" d="M-70 0 L-58 -46 L-46 0 Z" />
      <circle className="glow bob" cx="48" cy="-18" r="30" opacity="0.35" />
      <g transform="translate(48 -8)">
        <path className="flame flicker" d="M0 0 C-22 -8 -12 -26 0 -40 C2 -24 22 -18 0 0 Z" />
        <path
          className="glow flicker"
          d="M0 0 C-10 -5 -6 -13 0 -21 C2 -13 11 -9 0 0 Z"
          style={{ animationDelay: '-0.3s' }}
        />
      </g>
      <path className="ink" d="M30 -2 L66 -12 M66 -2 L30 -12" style={{ strokeWidth: 6 }} />
      {[0, 1.5, 3].map((delay) => (
        <circle
          key={delay}
          className="puff"
          cx="50"
          cy="-48"
          r="4"
          style={{ animationDelay: `${delay}s` }}
        />
      ))}
    </>
  )
}

function Observatory() {
  return (
    <>
      <path className="hill-4" d="M-112 16 Q0 -62 112 16 Z" />
      <rect className="wall" x="-38" y="-76" width="76" height="50" />
      <path className="leaf-c" d="M-44 -74 a44 40 0 0 1 88 0 Z" />
      <path className="ink" d="M6 -94 L46 -130" style={{ strokeWidth: 11 }} />
      <rect className="win" x="-24" y="-60" width="14" height="16" rx="3" />
      <rect className="wood" x="6" y="-52" width="16" height="26" rx="3" />
    </>
  )
}

function Windmill() {
  return (
    <>
      <path className="wall" d="M-22 0 L-12 -100 H12 L22 0 Z" />
      <path className="roof" d="M-17 -98 L0 -118 L17 -98 Z" />
      <rect className="wood" x="-7" y="-24" width="14" height="24" rx="6" />
      <g transform="translate(0 -96)">
        <g className="spin">
          {[0, 90, 180, 270].map((turn) => (
            <g key={turn} transform={`rotate(${turn})`}>
              <path className="ink" d="M0 0 V-62" />
              <path className="leaf-c" d="M2 -20 H18 V-60 H2 Z" />
            </g>
          ))}
        </g>
        <circle className="wood" r="6" />
      </g>
    </>
  )
}

function Garden() {
  const flowers: [number, number, string][] = [
    [-90, 48, 'leaf-a'],
    [-62, 72, 'leaf-c'],
    [-34, 40, 'wall'],
    [-6, 84, 'leaf-a'],
    [24, 54, 'leaf-c'],
    [54, 70, 'wall'],
    [82, 44, 'leaf-a'],
  ]
  return (
    <>
      {flowers.map(([x, height, colour], i) => (
        <g key={x} transform={`translate(${x} 0)`}>
          <g className="sway" style={{ animationDelay: `-${i * 0.6}s` }}>
            <path className="ink" d={`M0 0 V${-height}`} />
            {[0, 72, 144, 216, 288].map((turn) => (
              <circle
                key={turn}
                className={colour}
                r="8"
                cy="-10"
                transform={`translate(0 ${-height}) rotate(${turn} 0 0)`}
              />
            ))}
            <circle className="glow" cy={-height} r="6" />
          </g>
        </g>
      ))}
      {[
        [-48, -108],
        [66, -96],
      ].map(([x, y]) => (
        <g key={x} transform={`translate(${x} ${y})`}>
          <g className="float">
            <g className="flutter">
              <path className="leaf-c" d="M0 0 C-18 -20 -20 4 0 2 C20 4 18 -20 0 0 Z" />
            </g>
          </g>
        </g>
      ))}
    </>
  )
}

const LANDMARKS: Record<SceneName, () => ReactNode> = {
  home: Cottage,
  calendar: ClockTower,
  goals: Peaks,
  health: Cyclist,
  wallet: Stall,
  people: Swing,
  reading: Books,
  journal: Camp,
  review: Observatory,
  settings: Windmill,
  lifestyle: Garden,
}

export function Landmark({ scene }: { scene: SceneName }) {
  const Art = LANDMARKS[scene]
  return <Art />
}
