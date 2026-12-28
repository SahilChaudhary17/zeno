import { useCallback, useEffect, useState } from 'react'
import { toast } from 'sonner'
import { useApi } from '@/shared/hooks/use-api'
import { errorMessage } from '@/shared/lib/error-message'
import type { VoiceConfig } from '@/shared/types/api'

const OFF: VoiceConfig = { wake_word_enabled: false, keywords: [], pause_ms: 2500 }

/** The wake phrases from the server, and whether this user has asked Zeno to listen for them. */
export function useWakeSettings() {
  const api = useApi()
  const [config, setConfig] = useState(OFF)

  useEffect(() => {
    api<VoiceConfig>('/companion/voice-config')
      .then(setConfig)
      .catch(() => {}) // tap to talk and typing still work
  }, [api])

  const setEnabled = useCallback(
    async (on: boolean) => {
      try {
        await api('/me/settings', { method: 'PATCH', body: { wake_word_enabled: on } })
        setConfig((old) => ({ ...old, wake_word_enabled: on }))
      } catch (error) {
        toast.error(errorMessage(error))
      }
    },
    [api],
  )

  return {
    enabled: config.wake_word_enabled,
    keywords: config.keywords,
    pauseMs: config.pause_ms,
    setEnabled,
  }
}
