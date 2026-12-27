import { useCallback, useState } from 'react'
import { toast } from 'sonner'
import { useApi } from '@/shared/hooks/use-api'
import { useVoiceRecorder } from '@/shared/hooks/use-voice-recorder'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'
import type { CompanionResponse } from '@/shared/types/api'

interface Heard {
  transcript: string | null
  reply: CompanionResponse | null
}

/** Speech to text only: the words go into a field for the user to check and save. */
export function useDictation(onText: (text: string) => void) {
  const api = useApi()
  const [transcribing, setTranscribing] = useState(false)

  const send = useCallback(
    async (clips: Blob[]) => {
      const form = new FormData()
      form.append('request_id', crypto.randomUUID())
      clips.forEach((clip, i) => form.append('audio', clip, `speech-${i}`))
      setTranscribing(true)
      try {
        const heard = await api<Heard>('/companion/transcribe', { method: 'POST', body: form })
        const text = heard.transcript ?? heard.reply?.transcript
        if (text) onText(text)
        if (heard.reply) toast.error(heard.reply.reply_text)
      } catch (caught) {
        toast.error(errorMessage(caught))
      } finally {
        setTranscribing(false)
      }
    },
    [api, onText],
  )
  const denied = useCallback(() => toast.error(strings.companion.micDenied), [])
  const { recording, start, stop } = useVoiceRecorder(send, denied)

  return { recording, transcribing, start, stop }
}
