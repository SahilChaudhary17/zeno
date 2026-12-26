import { useCallback, useEffect, useState } from 'react'
import { useApi } from '@/shared/hooks/use-api'
import { useDay } from '@/shared/hooks/use-day'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'
import type { CompanionResponse } from '@/shared/types/api'

/** One companion turn at a time. What changed is only ever what the backend reports. */
export function useCompanion() {
  const api = useApi()
  const { refresh } = useDay()
  const [response, setResponse] = useState<CompanionResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [mock, setMock] = useState(false)

  useEffect(() => {
    api<{ mock: boolean }>('/health')
      .then((health) => setMock(health.mock))
      .catch(() => {})
  }, [api])

  const turn = useCallback(
    async (path: string, body: unknown) => {
      setBusy(true)
      setError(null)
      try {
        setResponse(await api<CompanionResponse>(path, { method: 'POST', body }))
        refresh()
      } catch (caught) {
        setError(errorMessage(caught))
      } finally {
        setBusy(false)
      }
    },
    [api, refresh],
  )

  const sendText = useCallback(
    (text: string) => turn('/companion/text', { request_id: crypto.randomUUID(), text }),
    [turn],
  )

  const sendAudio = useCallback(
    (audio: Blob) => {
      const form = new FormData()
      form.append('request_id', crypto.randomUUID())
      form.append('audio', audio, 'speech')
      return turn('/companion/voice', form)
    },
    [turn],
  )

  const undo = useCallback(
    async (batchId: string) => {
      await turn('/companion/undo', { request_id: crypto.randomUUID(), batch_id: batchId })
    },
    [turn],
  )

  const fail = useCallback(() => setError(strings.companion.micDenied), [])

  return { response, error, busy, mock, sendText, sendAudio, undo, fail }
}
