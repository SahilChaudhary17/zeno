import { useCallback, useEffect, useRef, useState } from 'react'
import { toast } from '@/shared/components/toaster'
import { useApi } from '@/shared/hooks/use-api'
import { useDay } from '@/shared/hooks/use-day'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'
import type { CloseDayReply, CompanionResponse, Task, Transcription } from '@/shared/types/api'

const IDLE_MS = 10 * 60_000 // the server's COMPANION_IDLE_MINUTES

/** The close-the-day question being answered. */
export interface Closing {
  date: string
  step: Exclude<CloseDayReply['step'], 'done'>
  leftovers: Task[]
}

export interface Turn {
  response: CompanionResponse
  undone: boolean
}

/** A new undo reply means the latest change in the thread was taken back. */
function markUndone(thread: Turn[], batchId?: string): Turn[] {
  const at = batchId
    ? thread.findIndex((t) => t.response.batch_id === batchId)
    : thread.findLastIndex((t) => t.response.batch_id && !t.undone)
  return thread.map((t, i) => (i === at ? { ...t, undone: true } : t))
}

/**
 * The conversation: follow-ups share a session until the companion is closed or goes quiet.
 * What changed is only ever what the backend reports.
 */
export function useCompanion() {
  const api = useApi()
  const { refresh } = useDay()
  const [thread, setThread] = useState<Turn[]>([])
  const [error, setError] = useState<string | null>(null)
  const [limited, setLimited] = useState(false) // a usage limit was hit
  const [busy, setBusy] = useState(false)
  const [mock, setMock] = useState(false)
  const [pending, setPending] = useState<string | null>(null)
  const [transcribing, setTranscribing] = useState(false)
  const session = useRef<{ id: string; lastAt: number }>({ id: crypto.randomUUID(), lastAt: 0 })
  const [closing, setClosing] = useState<Closing | null>(null)
  const closingRef = useRef<Closing | null>(null) // read by callbacks made before the last render
  const [postcard, setPostcard] = useState<string | null>(null) // the day just closed

  const keepClosing = useCallback((next: Closing | null) => {
    closingRef.current = next
    setClosing(next)
  }, [])

  /** Asked again each time the panel opens: the server's setting can change under an open tab. */
  const report = useCallback((caught: unknown) => {
    const { code } = (caught ?? {}) as { code?: string }
    if (code === 'demo_limit') setLimited(true)
    setError(errorMessage(caught))
  }, [])

  const checkMode = useCallback(() => {
    api<{ mock: boolean }>('/health')
      .then((health) => setMock(health.mock))
      .catch(() => {})
  }, [api])

  const end = useCallback(() => {
    const { id, lastAt } = session.current
    if (lastAt) {
      api(`/companion/sessions/${id}/end`, { method: 'POST', keepalive: true }).catch(() => {})
    }
    session.current = { id: crypto.randomUUID(), lastAt: 0 }
    keepClosing(null)
    setThread([])
    setError(null)
    setLimited(false)
  }, [api, keepClosing])

  useEffect(() => {
    window.addEventListener('pagehide', end)
    return () => window.removeEventListener('pagehide', end)
  }, [end])

  /** The id to send with the next message. */
  const sessionId = useCallback(() => {
    const { lastAt } = session.current
    if (lastAt && Date.now() - lastAt >= IDLE_MS) end()
    session.current.lastAt = Date.now()
    return session.current.id
  }, [end])

  const request = useCallback(
    async (path: string, body: unknown) => {
      const mine = session.current.id
      setBusy(true)
      setError(null)
      try {
        const response = await api<CompanionResponse>(path, { method: 'POST', body })
        refresh()
        return { response, current: session.current.id === mine }
      } catch (caught) {
        report(caught)
        return null
      } finally {
        setBusy(false)
      }
    },
    [api, refresh, report],
  )

  const undo = useCallback(
    async (batchId: string) => {
      const result = await request('/companion/undo', {
        request_id: crypto.randomUUID(),
        batch_id: batchId,
      })
      if (!result) return
      setThread((old) => [
        ...markUndone(old, batchId),
        { response: result.response, undone: false },
      ])
    },
    [request],
  )

  const show = useCallback(
    (response: CompanionResponse, current: boolean) => {
      const { batch_id: batch, executed } = response
      if (batch && executed.length) toast.applied(executed.length, () => void undo(batch))
      if (!current) return // closed while we waited
      if (response.outcome === 'quota_exceeded') setLimited(true)
      const tookBack = response.outcome === 'executed' && !executed.length // "undo that"
      setThread((old) => [...(tookBack ? markUndone(old) : old), { response, undone: false }])
    },
    [undo],
  )

  /** Start the close-the-day questions, or send the answer to the one on screen. */
  const closeDay = useCallback(
    async (path: string, body: Record<string, unknown>) => {
      const mine = session.current.id
      session.current.lastAt = Date.now()
      setBusy(true)
      setError(null)
      try {
        const reply = await api<CloseDayReply>(path, {
          method: 'POST',
          body: { request_id: crypto.randomUUID(), ...body },
        })
        refresh()
        const current = session.current.id === mine
        if (current) {
          const { date, step, leftovers } = reply
          keepClosing(step === 'done' ? null : { date, step, leftovers })
          if (step === 'done') setPostcard(date)
        }
        show(reply.response, current)
        return reply.response
      } catch (caught) {
        report(caught)
        return null
      } finally {
        setBusy(false)
      }
    },
    [api, refresh, keepClosing, show, report],
  )

  const startClosing = useCallback(() => closeDay('/close-day/start', {}), [closeDay])

  /** Nothing to say: move to the next question. */
  const skipStep = useCallback(() => {
    const at = closingRef.current
    if (at) void closeDay('/close-day/answer', { date: at.date, step: at.step, text: null })
  }, [closeDay])

  /** A leftover dealt with by its button: it leaves the list. */
  const settled = useCallback(
    (taskId: number) => {
      const at = closingRef.current
      if (at) keepClosing({ ...at, leftovers: at.leftovers.filter((t) => t.id !== taskId) })
    },
    [keepClosing],
  )

  const turn = useCallback(
    async (text: string, id: string) => {
      setPending(text) // shown at once: a reply can take a few seconds
      const at = closingRef.current
      if (at) {
        const reply = await closeDay('/close-day/answer', { date: at.date, step: at.step, text })
        setPending(null)
        return reply
      }
      const result = await request('/companion/text', {
        request_id: crypto.randomUUID(),
        session_id: id,
        text,
      })
      setPending(null)
      if (result) show(result.response, result.current)
      // "Close my day": the first question is what gets spoken.
      if (result?.response.flow === 'close_day:start') return startClosing()
      return result?.response ?? null
    },
    [request, show, closeDay, startClosing],
  )

  const sendText = useCallback((text: string) => turn(text, sessionId()), [turn, sessionId])

  /**
   * In two steps, so the words are on screen while Zeno works on them. `take` may claim what was
   * heard, which is then not acted on.
   */
  const sendAudio = useCallback(
    async (clips: Blob[], take?: (heard: string) => boolean) => {
      const form = new FormData()
      form.append('request_id', crypto.randomUUID())
      clips.forEach((clip, i) => form.append('audio', clip, `speech-${i}`))
      const id = sessionId()
      setBusy(true)
      setTranscribing(true)
      setError(null)
      try {
        const heard = await api<Transcription>('/companion/transcribe', {
          method: 'POST',
          body: form,
        })
        const language = heard.language ?? null
        if (heard.reply) {
          show(heard.reply, session.current.id === id)
          return { response: null, language, taken: false }
        }
        if (heard.transcript && take?.(heard.transcript)) {
          return { response: null, language, taken: true }
        }
        const response = heard.transcript ? await turn(heard.transcript, id) : null
        return { response, language, taken: false }
      } catch (caught) {
        report(caught)
        return null
      } finally {
        setTranscribing(false)
        setBusy(false)
      }
    },
    [api, sessionId, show, turn, report],
  )

  const fail = useCallback(() => setError(strings.companion.micDenied), [])

  return {
    thread,
    pending,
    transcribing,
    error,
    limited,
    busy,
    mock,
    checkMode,
    sendText,
    sendAudio,
    undo,
    end,
    fail,
    closing,
    closingRef,
    startClosing,
    skipStep,
    settled,
    postcard,
    setPostcard,
  }
}
