import { useCallback, useEffect, useRef, useState } from 'react'
import { useApi } from '@/shared/hooks/use-api'
import type { useCompanion } from '@/shared/hooks/use-companion'
import { useWakeSettings } from '@/shared/hooks/use-wake-settings'
import { useWakeWord } from '@/shared/hooks/use-wake-word'
import { endsAfter, isExit, isStop } from '@/shared/lib/exit-phrases'
import type { Speech } from '@/shared/types/api'

/** After the follow-up window, the wake phrase picks the same conversation up for this long. */
const RESUME_MS = 5 * 60_000
/** A word or two says little about which language is being spoken. */
const SHORT_WORDS = 2

interface Options {
  companion: ReturnType<typeof useCompanion>
  /** The mic is being recorded by tap to talk. */
  recording: boolean
  onOpen: () => void
  onClose: () => void
}

/**
 * The conversation by voice: wake phrase, command, spoken reply, then follow-ups without the
 * phrase until the user says they are done or goes quiet.
 */
export function useHandsFree({ companion, recording, onOpen, onClose }: Options) {
  const api = useApi()
  const settings = useWakeSettings()
  const [speaking, setSpeaking] = useState(false)
  const [spoken, setSpoken] = useState<string | null>(null)
  const turn = useRef(0) // bumped to abandon a turn that is under way
  const askedMore = useRef(false)
  const hushed = useRef(false) // the user tapped to skip this reply
  const language = useRef('en-IN')
  const resume = useRef<number | undefined>(undefined)
  const converse = useRef<(clips: Blob[]) => void>(() => {})

  const forget = useCallback(() => {
    window.clearTimeout(resume.current)
    askedMore.current = false
    setSpoken(null)
  }, [])

  const close = useCallback(() => {
    forget()
    language.current = 'en-IN'
    onClose()
  }, [forget, onClose])

  const wake = useWakeWord({
    ...settings,
    paused: recording || companion.busy || speaking,
    onWake: useCallback(() => {
      turn.current++
      window.clearTimeout(resume.current)
      onOpen()
    }, [onOpen]),
    onAudio: useCallback((clips: Blob[]) => converse.current(clips), []),
    onDenied: companion.fail,
    onQuiet: useCallback(() => {
      // Keep the conversation for a while, then close it.
      window.clearTimeout(resume.current)
      resume.current = window.setTimeout(close, RESUME_MS)
    }, [close]),
  })
  const { play, listen, cancel: stopCapture, stopPlaying } = wake

  /** Speaks a reply or a fixed line. The words stay on screen if the voice fails. */
  const say = useCallback(
    async (what: { request_id: string } | { line: 'goodbye' }) => {
      const mine = turn.current
      hushed.current = false
      setSpeaking(true)
      try {
        const speech = await api<Speech>('/companion/speech', {
          method: 'POST',
          body: { ...what, language: language.current },
        })
        if (mine !== turn.current) return
        askedMore.current = speech.asks_more
        setSpoken(speech.text)
        const bytes = Uint8Array.from(atob(speech.audio), (c) => c.charCodeAt(0))
        // A tap while the voice was still being made.
        if (!hushed.current) await play(bytes.buffer)
      } catch (error) {
        console.warn('speech unavailable', error)
      } finally {
        setSpeaking(false)
      }
    },
    [api, play],
  )

  const { sendAudio, closingRef: closing } = companion
  useEffect(() => {
    converse.current = async (clips) => {
      const mine = ++turn.current
      setSpoken(null)
      const result = await sendAudio(clips, (heard) =>
        closing.current ? isStop(heard) : isExit(heard, askedMore.current),
      )
      if (mine !== turn.current) return
      if (!result) return listen() // the error is on screen; let them try again
      const words = result.response?.transcript?.split(/\s+/).length ?? 0
      if (result.language && words > SHORT_WORDS) language.current = result.language
      if (result.taken) {
        await say({ line: 'goodbye' })
        if (mine === turn.current) close()
        return
      }
      const done = result.response
      if (done) await say({ request_id: done.request_id })
      if (mine !== turn.current) return
      // A question of ours still needs its answer.
      if (done?.outcome === 'executed' && endsAfter(done.transcript ?? '')) return close()
      listen()
    }
  }, [sendAudio, say, listen, close, closing])

  /** Skips the rest of the reply, so the next words are heard. */
  const interrupt = useCallback(() => {
    hushed.current = true
    stopPlaying()
  }, [stopPlaying])

  const cancel = useCallback(() => {
    turn.current++
    forget()
    stopCapture()
    stopPlaying()
  }, [forget, stopCapture, stopPlaying])

  useEffect(() => () => window.clearTimeout(resume.current), [])

  return { ...wake, settings, speaking, spoken, interrupt, cancel }
}
