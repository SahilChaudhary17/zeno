import { useCallback, useEffect, useRef, useState } from 'react'

const SILENCE_MS = 4000 // this long without speech ends a hands-free recording
const PAUSE_MS = 700 // a breath: a safe place to cut
const MIN_SEGMENT_MS = 12_000
const MAX_SEGMENT_MS = 25_000 // Sarvam's REST transcription takes up to 30 s
const MAX_MS = 180_000
const SPEECH_LEVEL = 0.02

/**
 * Records speech as a series of short, complete clips, cut at pauses. It ends when stopped, at the
 * time limit, or (unless the button is being held) after a long silence.
 */
export function useVoiceRecorder(
  onAudio: (clips: Blob[], seconds: number) => void,
  onDenied: () => void,
) {
  const [recording, setRecording] = useState(false)
  const stopRef = useRef<((send: boolean) => void) | null>(null)
  const startingRef = useRef<{ cancelled: boolean } | null>(null)

  const end = useCallback((send: boolean) => {
    if (startingRef.current) startingRef.current.cancelled = true
    stopRef.current?.(send)
  }, [])
  const stop = useCallback(() => end(true), [end])
  const cancel = useCallback(() => end(false), [end])

  const start = useCallback(
    async (held = false) => {
      if (stopRef.current || startingRef.current) return
      const starting = { cancelled: false }
      startingRef.current = starting
      let stream: MediaStream
      try {
        stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      } catch {
        onDenied()
        return
      } finally {
        startingRef.current = null
      }
      // Let go before the microphone was ready: there is nothing to record.
      if (starting.cancelled) {
        stream.getTracks().forEach((track) => track.stop())
        return
      }

      const audio = new AudioContext()
      const analyser = audio.createAnalyser()
      audio.createMediaStreamSource(stream).connect(analyser)
      const samples = new Float32Array(analyser.fftSize)
      const clips: { blob: Blob; spoken: boolean; ms: number }[] = []
      const startedAt = performance.now()
      let heardAt: number | null = null
      let send = true

      function clip() {
        const recorder = new MediaRecorder(stream, { audioBitsPerSecond: 32_000 })
        const chunks: Blob[] = []
        const from = performance.now()
        const part = { recorder, from, spoken: false, last: true }
        recorder.ondataavailable = (event) => chunks.push(event.data)
        recorder.onstop = () => {
          if (chunks.length) {
            const blob = new Blob(chunks, { type: recorder.mimeType })
            clips.push({ blob, spoken: part.spoken, ms: performance.now() - from })
          }
          if (!part.last) return
          stream.getTracks().forEach((track) => track.stop())
          void audio.close()
          stopRef.current = null
          setRecording(false)
          // Silent clips cost voice time; keep them only if nothing was heard at all.
          const spoken = clips.filter((c) => c.spoken)
          const kept = spoken.length ? spoken : clips
          if (send && kept.length) {
            const seconds = kept.reduce((sum, c) => sum + c.ms, 0) / 1000
            onAudio(
              kept.map((c) => c.blob),
              seconds,
            )
          }
        }
        recorder.start()
        return part
      }

      let finished = false
      let current = clip()

      const timer = window.setInterval(() => {
        analyser.getFloatTimeDomainData(samples)
        const level = Math.sqrt(samples.reduce((sum, v) => sum + v * v, 0) / samples.length)
        const now = performance.now()
        if (level > SPEECH_LEVEL) {
          heardAt = now
          current.spoken = true
        }
        const quiet = now - (heardAt ?? startedAt)
        const gaveUp = !held && quiet > (heardAt === null ? 10_000 : SILENCE_MS)
        // Opened and said nothing: don't send silence.
        if (gaveUp || now - startedAt > MAX_MS) return stopRef.current?.(heardAt !== null)
        const length = now - current.from
        if (length > MAX_SEGMENT_MS || (length > MIN_SEGMENT_MS && quiet > PAUSE_MS)) {
          const done = current
          current = clip()
          done.last = false
          done.recorder.stop()
        }
      }, 100)

      stopRef.current = (shouldSend) => {
        if (finished) return
        finished = true
        send = shouldSend
        window.clearInterval(timer)
        current.recorder.stop()
      }
      setRecording(true)
    },
    [onAudio, onDenied],
  )

  useEffect(() => () => end(false), [end])

  return { recording, start, stop, cancel }
}
