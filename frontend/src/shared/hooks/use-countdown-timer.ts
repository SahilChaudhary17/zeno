import { useEffect, useState } from 'react'

/** A seconds countdown kept against the clock, so a sleeping tab doesn't stretch it. */
export function useCountdownTimer(onDone?: () => void) {
  const [endsAt, setEndsAt] = useState<number | null>(null)
  const [left, setLeft] = useState(0)

  useEffect(() => {
    if (endsAt === null) return
    const tick = () => {
      const remaining = Math.max(0, Math.round((endsAt - Date.now()) / 1000))
      setLeft(remaining)
      if (remaining > 0) return
      setEndsAt(null)
      onDone?.()
    }
    const id = window.setInterval(tick, 250)
    return () => window.clearInterval(id)
  }, [endsAt, onDone])

  return {
    left,
    running: endsAt !== null,
    start: (seconds: number) => {
      setLeft(seconds)
      setEndsAt(Date.now() + seconds * 1000)
    },
    stop: () => {
      setEndsAt(null)
      setLeft(0)
    },
  }
}
