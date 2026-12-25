import { Button } from '@/shared/components/ui/button'
import { useAuth } from '@/shared/hooks/use-auth'
import { strings } from '@/shared/lib/strings'

export function AuthStatusScreen() {
  const { status, retry } = useAuth()

  return (
    <main className="flex min-h-svh flex-col items-center justify-center gap-4 p-6">
      {status === 'unreachable' ? (
        <>
          <p role="alert">{strings.errors.byCode.network_error}</p>
          <Button onClick={retry}>{strings.retry}</Button>
        </>
      ) : (
        <p role="status" className="text-muted-foreground">
          {strings.loading}
        </p>
      )}
    </main>
  )
}
