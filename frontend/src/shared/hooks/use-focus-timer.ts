import { useEffect, useState } from 'react'
import { useDay } from '@/shared/hooks/use-day'
import type { FocusTimer } from '@/shared/types/api'

/** Seconds to go. A running timer is read against its end, so a sleeping tab stays right. */
function secondsLeft(timer: FocusTimer, now: number) {
  if (!timer.ends_at) return timer.left_seconds
  const left = Math.ceil((Date.parse(timer.ends_at) - now) / 1000)
  return Math.min(timer.minutes * 60, Math.max(0, left))
}

/**
 * The focus timer as the server keeps it, wherever it was started: here, in another tab or by
 * the companion. Ticks while it runs.
 */
export function useFocusTimer() {
  const { day } = useDay()
  const timer = day?.focus.timer ?? null
  const running = Boolean(timer?.ends_at)
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    if (!running) return
    const tick = () => setNow(Date.now())
    tick()
    const id = window.setInterval(tick, 250)
    return () => window.clearInterval(id)
  }, [running])

  return { timer, left: timer ? secondsLeft(timer, now) : 0 }
}
