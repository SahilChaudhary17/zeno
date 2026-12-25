import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import { useAuth } from '@/shared/hooks/use-auth'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'

export default function Home() {
  const { user, logout, logoutAll } = useAuth()
  const [error, setError] = useState<string | null>(null)

  async function run(action: () => Promise<void>) {
    setError(null)
    try {
      await action()
    } catch (caught) {
      setError(errorMessage(caught))
    }
  }

  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 p-8">
      <h1 className="text-3xl font-semibold">
        {strings.home.greeting(user?.display_name ?? strings.appName)}
      </h1>
      <p className="text-muted-foreground">{strings.tagline}</p>
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => run(logout)}>{strings.home.logout}</Button>
        <Button variant="outline" onClick={() => run(logoutAll)}>
          {strings.home.logoutAll}
        </Button>
      </div>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
    </main>
  )
}
