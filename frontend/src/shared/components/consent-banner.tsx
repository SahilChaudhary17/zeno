import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import { useAuth } from '@/shared/hooks/use-auth'
import { consent, setConsent, type Consent } from '@/shared/lib/attribution'
import { strings } from '@/shared/lib/strings'

const t = strings.consent

/** Asked once, before sign-in. Accepting and rejecting are equally easy. */
export function ConsentBanner() {
  const { status } = useAuth()
  const [answered, setAnswered] = useState(() => consent() !== null)
  if (answered || status !== 'anon') return null

  function answer(choice: Consent) {
    setConsent(choice)
    setAnswered(true)
  }

  return (
    <aside
      aria-label={t.title}
      className="fixed inset-x-3 bottom-3 z-30 mx-auto flex max-w-xl flex-col gap-3 rounded-xl border bg-card p-4 text-sm shadow-lg sm:flex-row sm:items-center"
    >
      <p className="flex-1">
        {t.text}{' '}
        <a href="/legal/privacy" target="_blank" rel="noreferrer" className="underline">
          {strings.legal.privacy}
        </a>
      </p>
      <div className="grid shrink-0 grid-cols-2 gap-2">
        <Button variant="outline" size="sm" onClick={() => answer('denied')}>
          {t.reject}
        </Button>
        <Button variant="outline" size="sm" onClick={() => answer('granted')}>
          {t.accept}
        </Button>
      </div>
    </aside>
  )
}
