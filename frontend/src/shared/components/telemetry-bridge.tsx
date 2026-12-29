import { useEffect, useRef } from 'react'
import { useLocation } from 'react-router'
import { useAuth } from '@/shared/hooks/use-auth'
import { currentTouch } from '@/shared/lib/attribution'
import { post, setTracking, track } from '@/shared/lib/telemetry'

const VISIT_KEY = 'zeno.visit'

/** Turns auth and route changes into analytics. Renders nothing. */
export function TelemetryBridge() {
  const { status, user } = useAuth()
  const { pathname } = useLocation()
  const opened = useRef(false)
  const on = !!user && user.telemetry_consent && !user.demo && user.role === 'user'

  // A signed-out arrival is counted once a tab, anonymously.
  useEffect(() => {
    if (status !== 'anon') return
    try {
      if (sessionStorage.getItem(VISIT_KEY)) return
      sessionStorage.setItem(VISIT_KEY, '1')
    } catch {
      return
    }
    post('/telemetry/visit', currentTouch())
  }, [status])

  useEffect(() => {
    setTracking(on)
    if (!on) return
    if (!opened.current) {
      opened.current = true
      track('app_opened', {
        installed: window.matchMedia('(display-mode: standalone)').matches,
      })
    }
    track('page_viewed', { page: pathname })
  }, [on, pathname])

  return null
}
