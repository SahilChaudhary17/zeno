import { useEffect, useState } from 'react'

/** Counts down from `minutes`. Time comes from the clock, so a throttled tab stays accurate. */
export function useCountdown(initialMinutes: number) {
  const [minutes, setMinutes] = useState(initialMinutes)
  const [left, setLeft] = useState(initialMinutes * 60) // seconds
  const [endsAt, setEndsAt] = useState<number | null>(null)

  useEffect(() => {
    if (endsAt === null) return
    const id = window.setInterval(() => {
      const remaining = Math.max(0, Math.round((endsAt - Date.now()) / 1000))
      setLeft(remaining)
      if (!remaining) setEndsAt(null)
    }, 250)
    return () => window.clearInterval(id)
  }, [endsAt])

  function reset(next: number = minutes) {
    setMinutes(next)
    setLeft(next * 60)
    setEndsAt(null)
  }

  return {
    minutes,
    left,
    running: endsAt !== null,
    start: () => setEndsAt(Date.now() + (left || minutes * 60) * 1000),
    pause: () => setEndsAt(null),
    reset,
  }
}
