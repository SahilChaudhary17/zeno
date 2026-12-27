import { useSyncExternalStore } from 'react'

export type Phase = 'dawn' | 'day' | 'dusk' | 'night'
export type Weather = 'clear' | 'cloudy' | 'rain' | 'snow'

export const PHASES: Phase[] = ['dawn', 'day', 'dusk', 'night']
export const WEATHERS: Weather[] = ['clear', 'cloudy', 'rain', 'snow']

export function phaseAt(minutes: number): Phase {
  if (minutes >= 5 * 60 && minutes < 11 * 60) return 'dawn'
  if (minutes >= 11 * 60 && minutes < 17 * 60) return 'day'
  if (minutes >= 17 * 60 && minutes < 20 * 60) return 'dusk'
  return 'night'
}

/** The user's pick for every banner. A null phase follows the clock. */
interface Sky {
  phase: Phase | null
  weather: Weather
}

const KEY = 'zeno.sky'
const listeners = new Set<() => void>()

function load(): Sky {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<Sky>
    return {
      phase: PHASES.find((p) => p === saved.phase) ?? null,
      weather: WEATHERS.find((w) => w === saved.weather) ?? 'clear',
    }
  } catch {
    return { phase: null, weather: 'clear' }
  }
}

let current: Sky | undefined

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export function setSky(change: Partial<Sky>) {
  current = { ...(current ?? load()), ...change }
  try {
    localStorage.setItem(KEY, JSON.stringify(current))
  } catch {
    // Private mode: the pick lasts until reload.
  }
  listeners.forEach((listener) => listener())
}

export function useSky(): Sky {
  return useSyncExternalStore(subscribe, () => (current ??= load()))
}
