import { useCallback, useEffect, useSyncExternalStore } from 'react'
import { useApi } from '@/shared/hooks/use-api'
import type { WeatherReport } from '@/shared/lib/sky'

const REFRESH_MS = 15 * 60_000

// One report shared by every banner and the companion. The location itself is never kept.
let report: WeatherReport | null = null
let askedAt = 0
const listeners = new Set<() => void>()

function publish(next: WeatherReport) {
  report = next
  listeners.forEach((listener) => listener())
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** The live weather, and `locate` to ask for the location the first time. */
export function useSky() {
  const api = useApi()
  const current = useSyncExternalStore(subscribe, () => report)

  const locate = useCallback(() => {
    if (!navigator.geolocation || Date.now() - askedAt < REFRESH_MS) return
    askedAt = Date.now()
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        const body = { latitude: coords.latitude, longitude: coords.longitude }
        api<WeatherReport>('/weather', { method: 'POST', body })
          .then(publish)
          .catch(() => {
            askedAt = 0 // try again on the next ask
          })
      },
      () => {
        askedAt = 0
      },
      { maximumAge: REFRESH_MS, timeout: 10_000 },
    )
  }, [api])

  useEffect(() => {
    // Already allowed earlier: show the weather without a click or a prompt.
    const refresh = () =>
      void navigator.permissions
        ?.query({ name: 'geolocation' })
        .then((permission) => permission.state === 'granted' && locate())
    refresh()
    const id = window.setInterval(refresh, REFRESH_MS)
    return () => window.clearInterval(id)
  }, [locate])

  return { report: current, locate }
}
