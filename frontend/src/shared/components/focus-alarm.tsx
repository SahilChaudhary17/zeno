import { useEffect, useRef } from 'react'
import { useDay } from '@/shared/hooks/use-day'
import { useNotifications } from '@/shared/hooks/use-notifications'
import { strings } from '@/shared/lib/strings'

const SETTLE_MS = 500 // past the end, so the server agrees it is over
const RETRY_MS = 3_000 // when the server's clock had not got there yet
const LATE_MS = 60_000 // a timer that ended longer ago than this is not announced aloud

/** Three rising notes. Silent where the browser has no Web Audio. */
function chime() {
  if (typeof AudioContext === 'undefined') return
  try {
    const audio = new AudioContext()
    ;[660, 880, 1320].forEach((frequency, i) => {
      const at = audio.currentTime + i * 0.22
      const tone = audio.createOscillator()
      const volume = audio.createGain()
      tone.frequency.value = frequency
      volume.gain.setValueAtTime(0.0001, at)
      volume.gain.exponentialRampToValueAtTime(0.25, at + 0.02)
      volume.gain.exponentialRampToValueAtTime(0.0001, at + 0.5)
      tone.connect(volume).connect(audio.destination)
      tone.start(at)
      tone.stop(at + 0.55)
    })
    window.setTimeout(() => void audio.close(), 1_500)
  } catch {
    // no sound is not worth an error
  }
}

function sayAloud(text: string) {
  if (!('speechSynthesis' in window)) return
  window.setTimeout(() => window.speechSynthesis.speak(new SpeechSynthesisUtterance(text)), 800)
}

/**
 * Says when the focus timer runs out, on any page. The server logs the session and raises the
 * notification (toast, inbox, system pop-up); this adds the sound and asks the server to look.
 */
export function FocusAlarm() {
  const { day, refresh } = useDay()
  const { list } = useNotifications()
  const timer = day?.focus.timer ?? null
  const wanted = list?.prefs.focus !== false
  const announced = useRef<string | null>(null)

  useEffect(() => {
    if (!timer?.ends_at) return
    const { id, minutes } = timer
    const endsAt = Date.parse(timer.ends_at)
    const wait = announced.current === id ? RETRY_MS : Math.max(endsAt - Date.now(), 0) + SETTLE_MS
    const handle = window.setTimeout(() => {
      if (announced.current !== id) {
        announced.current = id
        if (wanted && Date.now() - endsAt < LATE_MS) {
          chime()
          sayAloud(strings.home.timerDone(minutes))
        }
      }
      refresh()
    }, wait)
    return () => window.clearTimeout(handle)
  }, [timer, wanted, refresh])

  return null
}
