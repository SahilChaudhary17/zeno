import { useCallback, useState } from 'react'
import { toast } from 'sonner'
import { useApi } from '@/shared/hooks/use-api'
import { useDay } from '@/shared/hooks/use-day'
import { errorMessage } from '@/shared/lib/error-message'
import type { CompanionResponse } from '@/shared/types/api'

/**
 * The one way the UI writes. Every call goes through POST /tools/execute (the backend executor),
 * then the day is reloaded. A success toast offers Undo; a refusal shows the backend's reason.
 */
export function useTool() {
  const api = useApi()
  const { refresh } = useDay()
  const [pending, setPending] = useState(false)

  const undo = useCallback(
    async (batchId: string) => {
      try {
        await api('/companion/undo', {
          method: 'POST',
          body: { request_id: crypto.randomUUID(), batch_id: batchId },
        })
      } catch (caught) {
        toast.error(errorMessage(caught))
      }
      refresh()
    },
    [api, refresh],
  )

  const run = useCallback(
    async (tool: string, args: Record<string, unknown> = {}, quiet = false): Promise<boolean> => {
      setPending(true)
      try {
        const res = await api<CompanionResponse>('/tools/execute', {
          method: 'POST',
          body: { request_id: crypto.randomUUID(), tool, args },
        })
        refresh()
        if (res.outcome !== 'executed') {
          toast.error(res.rejected[0]?.reason ?? res.reply_text)
          return false
        }
        if (!quiet && res.batch_id) {
          const batchId = res.batch_id
          toast(res.executed.map((item) => item.summary).join('. '), {
            action: { label: 'Undo', onClick: () => void undo(batchId) },
          })
        }
        return true
      } catch (caught) {
        toast.error(errorMessage(caught))
        return false
      } finally {
        setPending(false)
      }
    },
    [api, refresh, undo],
  )

  return { run, pending }
}
