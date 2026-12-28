import { useCallback, useEffect, useRef, useState } from 'react'
import { createUtterance, SAMPLE_RATE } from '@/shared/lib/utterance'
import type { WakeKeyword } from '@/shared/types/api'

const PRE_BLOCKS = 30 // 3 s held in memory, never stored or sent unless the phrase is heard
const FOLLOW_PRE_BLOCKS = 5 // so the first syllable of a follow-up is not clipped
const FOLLOW_WAIT_MS = 10_000
const HIDDEN_MS = 30_000 // a hidden page gives up the mic this long after it has nothing to do
const THRESHOLD = 0.25
const BOOST = 1.5

/** Mic and spotter readings for diagnosing misses. Never audio or words. */
function debug(...facts: unknown[]) {
  if (import.meta.env.DEV || localStorage.getItem('zeno.wakeDebug'))
    console.info('[wake]', ...facts)
}

interface Options {
  enabled: boolean
  keywords: WakeKeyword[]
  pauseMs: number
  /** Ignore the mic: Zeno is busy, or it is already being recorded another way. */
  paused: boolean
  onWake: () => void
  onAudio: (clips: Blob[]) => void
  onDenied: () => void
  /** A follow-up was listened for and nothing was said. */
  onQuiet: () => void
}

interface Controls {
  end: (send: boolean) => void
  listen: () => void
  play: (audio: ArrayBuffer) => Promise<void>
  stopPlaying: () => void
  /** A conversation is under way. */
  busy: () => boolean
}

const IDLE: Controls = {
  end: () => {},
  listen: () => {},
  play: async () => {},
  stopPlaying: () => {},
  busy: () => false,
}

/**
 * Spots the wake phrase on this device (sherpa-onnx, in a worker), then records the command.
 * A hidden tab releases the mic once it has been idle for a while, never mid-conversation.
 */
export function useWakeWord(options: Options) {
  const { enabled, keywords, pauseMs } = options
  const [listening, setListening] = useState(false)
  const [capturing, setCapturing] = useState(false)
  const [failed, setFailed] = useState(false)
  const [blocked, setBlocked] = useState(false) // no audio until the page is clicked
  const latest = useRef(options)
  const controls = useRef(IDLE)

  useEffect(() => {
    latest.current = options
  })

  useEffect(() => {
    if (!enabled || !keywords.length) return
    let release: (() => void) | null = null
    let run = 0 // bumped to abandon a start that is still loading
    let on = false // started, or starting
    let hiding: number | undefined

    async function start() {
      const mine = ++run
      const stale = () => mine !== run
      // Loaded on demand: the spotter and its model are several megabytes.
      const [{ createKeywordSpotter }, data, metadata] = await Promise.all([
        import('@sherpaw/kws'),
        fetch('/wake/model.data').then((r) => r.arrayBuffer()),
        fetch('/wake/model.json').then((r) => r.json()),
      ])
      const spotter = await createKeywordSpotter({
        model: { data, metadata },
        keywords: keywords.map(({ label, sounds }) => ({
          label,
          matches: sounds.map((s) => ({ tokens: s.split(' ') })),
          threshold: THRESHOLD,
          score: BOOST,
        })),
      })
      if (stale()) return spotter.dispose()

      let stream: MediaStream
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          // Echo cancellation also swallowed the user's voice. The mic is ignored while Zeno speaks.
          audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true },
        })
      } catch {
        on = false
        spotter.dispose()
        latest.current.onDenied()
        return
      }
      const audio = new AudioContext({ sampleRate: SAMPLE_RATE })
      const close = () => {
        stream.getTracks().forEach((track) => track.stop())
        void audio.close()
        spotter.dispose()
      }
      await audio.audioWorklet.addModule('/wake/capture.js')
      if (stale()) return close()
      const node = new AudioWorkletNode(audio, 'capture')
      audio.createMediaStreamSource(stream).connect(node)
      // Without a click on this page yet, the browser may hold the audio until there is one.
      const resume = () => void audio.resume()
      const check = () => setBlocked(audio.state === 'suspended')
      audio.addEventListener('statechange', check)
      window.addEventListener('pointerdown', resume)
      window.addEventListener('keydown', resume)
      resume()
      check()

      const ring: Float32Array[] = []
      let utterance: ReturnType<typeof createUtterance> | null = null
      let waiting = 0 // blocks the spotter has not answered for
      let paused = false
      let peak = 0 // loudest sample since the last reading
      let blocks = 0
      let following = false // the command being recorded needs no wake phrase
      let voice: AudioBufferSourceNode | null = null // Zeno speaking

      function chime(pitch = 880) {
        const tone = audio.createOscillator()
        const gain = audio.createGain()
        tone.frequency.value = pitch
        gain.gain.setValueAtTime(0.15, audio.currentTime)
        gain.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.15)
        tone.connect(gain).connect(audio.destination)
        tone.start()
        tone.stop(audio.currentTime + 0.15)
      }

      function finish(send: boolean) {
        if (!utterance) return
        const clips = utterance.clips()
        const silent = following && !utterance.heard()
        utterance = null
        setCapturing(false)
        void spotter.reset()
        if (!send) return
        if (!silent) return latest.current.onAudio(clips)
        chime(440)
        latest.current.onQuiet()
      }

      function listen() {
        following = true
        utterance = createUtterance(
          ring.splice(0).slice(-FOLLOW_PRE_BLOCKS),
          latest.current.pauseMs,
          {
            waitMs: FOLLOW_WAIT_MS,
            leadInMs: 0,
          },
        )
        setCapturing(true)
      }

      function stopPlaying() {
        voice?.stop()
      }

      async function play(bytes: ArrayBuffer) {
        const buffer = await audio.decodeAudioData(bytes)
        stopPlaying()
        const source = audio.createBufferSource()
        source.buffer = buffer
        source.connect(audio.destination)
        voice = source
        await new Promise<void>((resolve) => {
          source.onended = () => {
            if (voice === source) voice = null
            resolve()
          }
          source.start()
        })
      }
      const busy = () => !!utterance || !!voice || latest.current.paused
      controls.current = { end: finish, listen, play, stopPlaying, busy }

      node.port.onmessage = ({ data: block }: MessageEvent<Float32Array>) => {
        for (const v of block) peak = Math.max(peak, Math.abs(v))
        if (++blocks % 30 === 0) {
          const state = utterance
            ? 'recording'
            : latest.current.paused || voice
              ? 'paused'
              : 'waiting'
          debug(`loudest in 3 s: ${peak.toFixed(3)} (speech is above 0.1), ${state}`)
          peak = 0
        }
        if (utterance) {
          if (utterance.add(block)) finish(true)
          return
        }
        // Zeno's own voice is never listened to.
        if (latest.current.paused || voice) {
          paused = true
          ring.length = 0
          return
        }
        if (paused) {
          paused = false
          void spotter.reset()
        }
        ring.push(block)
        if (ring.length > PRE_BLOCKS) ring.shift()
        if (waiting >= 3) return
        waiting++
        spotter
          .processAudio(block, SAMPLE_RATE)
          .then((hits) => {
            if (stale() || !hits.length || utterance || voice || latest.current.paused) return
            following = false
            debug(`heard "${hits[0].label}"`)
            utterance = createUtterance(ring.splice(0), latest.current.pauseMs)
            setCapturing(true)
            chime()
            latest.current.onWake()
          })
          .catch((error: unknown) => {
            if (!stale()) console.warn('wake spotter', error)
          })
          .finally(() => waiting--)
      }

      release = () => {
        node.port.onmessage = null
        window.removeEventListener('pointerdown', resume)
        window.removeEventListener('keydown', resume)
        audio.removeEventListener('statechange', check)
        stopPlaying()
        controls.current = IDLE
        close()
      }
      setFailed(false)
      setListening(true)
      debug(`ready, using microphone "${stream.getAudioTracks()[0]?.label}"`)
    }

    function stop() {
      run++
      on = false
      release?.()
      release = null
      setListening(false)
      setCapturing(false)
    }

    function follow() {
      window.clearTimeout(hiding)
      if (document.hidden) {
        debug('page hidden')
        // Windows can report a page hidden for a few seconds while it is still being used.
        hiding = window.setTimeout(() => (controls.current.busy() ? follow() : stop()), HIDDEN_MS)
        return
      }
      if (on) return
      on = true
      start().catch((error: unknown) => {
        on = false
        console.warn('wake word unavailable', error)
        setFailed(true)
      })
    }

    follow()
    document.addEventListener('visibilitychange', follow)
    return () => {
      document.removeEventListener('visibilitychange', follow)
      window.clearTimeout(hiding)
      stop()
    }
  }, [enabled, keywords, pauseMs])

  const finish = useCallback(() => controls.current.end(true), [])
  const cancel = useCallback(() => controls.current.end(false), [])
  const listen = useCallback(() => controls.current.listen(), [])
  const play = useCallback((audio: ArrayBuffer) => controls.current.play(audio), [])
  const stopPlaying = useCallback(() => controls.current.stopPlaying(), [])

  return {
    listening,
    capturing,
    failed: enabled && failed,
    blocked: listening && blocked,
    finish,
    cancel,
    listen,
    play,
    stopPlaying,
  }
}
