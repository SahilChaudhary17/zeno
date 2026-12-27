import { useCallback, useEffect, useRef, useState } from 'react'
import { toast } from '@/shared/components/toaster'
import { useApi } from '@/shared/hooks/use-api'
import { useDay } from '@/shared/hooks/use-day'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'
import type { CompanionResponse } from '@/shared/types/api'

const IDLE_MS = 10 * 60_000 // the server's COMPANION_IDLE_MINUTES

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
  const [busy, setBusy] = useState(false)
  const [mock, setMock] = useState(false)
  const session = useRef<{ id: string; lastAt: number }>({ id: crypto.randomUUID(), lastAt: 0 })

  useEffect(() => {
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
    setThread([])
    setError(null)
  }, [api])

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
        setError(errorMessage(caught))
        return null
      } finally {
        setBusy(false)
      }
    },
    [api, refresh],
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

  const turn = useCallback(
    async (path: string, body: unknown) => {
      const result = await request(path, body)
      if (!result) return
      const { response, current } = result
      const { batch_id: batch, executed } = response
      if (batch && executed.length) toast.applied(executed.length, () => void undo(batch))
      if (!current) return // closed while we waited
      const tookBack = response.outcome === 'executed' && !executed.length // "undo that"
      setThread((old) => [...(tookBack ? markUndone(old) : old), { response, undone: false }])
    },
    [request, undo],
  )

  const sendText = useCallback(
    (text: string) =>
      turn('/companion/text', {
        request_id: crypto.randomUUID(),
        session_id: sessionId(),
        text,
      }),
    [turn, sessionId],
  )

  const sendAudio = useCallback(
    (clips: Blob[], seconds: number) => {
      const form = new FormData()
      form.append('request_id', crypto.randomUUID())
      form.append('session_id', sessionId())
      form.append('seconds', seconds.toFixed(1))
      clips.forEach((clip, i) => form.append('audio', clip, `speech-${i}`))
      return turn('/companion/voice', form)
    },
    [turn, sessionId],
  )

  const fail = useCallback(() => setError(strings.companion.micDenied), [])

  return { thread, error, busy, mock, sendText, sendAudio, undo, end, fail }
}
