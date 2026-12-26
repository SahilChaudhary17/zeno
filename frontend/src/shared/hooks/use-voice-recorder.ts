import { useCallback, useEffect, useRef, useState } from 'react'

const SILENCE_MS = 1500
const MAX_MS = 28_000 // Sarvam's REST transcription takes up to 30 s
const SPEECH_LEVEL = 0.02

/** Push to talk: records until stopped, after a pause in speech, or at the time limit. */
export function useVoiceRecorder(onAudio: (audio: Blob) => void, onDenied: () => void) {
  const [recording, setRecording] = useState(false)
  const stopRef = useRef<((send: boolean) => void) | null>(null)

  const stop = useCallback(() => stopRef.current?.(true), [])

  const start = useCallback(async () => {
    if (stopRef.current) return
    let stream: MediaStream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch {
      onDenied()
      return
    }
    const recorder = new MediaRecorder(stream)
    const chunks: Blob[] = []
    const audio = new AudioContext()
    const analyser = audio.createAnalyser()
    audio.createMediaStreamSource(stream).connect(analyser)
    const samples = new Float32Array(analyser.fftSize)
    const startedAt = performance.now()
    let heardAt: number | null = null
    let send = true

    const timer = window.setInterval(() => {
      analyser.getFloatTimeDomainData(samples)
      const level = Math.sqrt(samples.reduce((sum, v) => sum + v * v, 0) / samples.length)
      const now = performance.now()
      if (level > SPEECH_LEVEL) heardAt = now
      const paused = heardAt !== null && now - heardAt > SILENCE_MS
      if (paused || now - startedAt > MAX_MS) stopRef.current?.(true)
    }, 100)

    recorder.ondataavailable = (event) => chunks.push(event.data)
    recorder.onstop = () => {
      window.clearInterval(timer)
      stream.getTracks().forEach((track) => track.stop())
      void audio.close()
      stopRef.current = null
      setRecording(false)
      if (send && chunks.length) onAudio(new Blob(chunks, { type: recorder.mimeType }))
    }
    stopRef.current = (shouldSend) => {
      send = shouldSend
      if (recorder.state !== 'inactive') recorder.stop()
    }
    recorder.start()
    setRecording(true)
  }, [onAudio, onDenied])

  useEffect(() => () => stopRef.current?.(false), [])

  return { recording, start, stop }
}
