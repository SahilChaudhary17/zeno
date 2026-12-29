import { Link } from 'react-router'
import { Button } from '@/shared/components/ui/button'
import { strings } from '@/shared/lib/strings'

/** In place of a Google step's form: still checking, or nothing waiting in this browser. */
export function GoogleStepStatus({ status }: { status: 'loading' | 'expired' }) {
  if (status === 'loading') {
    return <p className="text-center text-sm text-muted-foreground">{strings.google.loading}</p>
  }
  return (
    <div className="flex flex-col items-center gap-4 text-center">
      <p role="alert" className="text-sm text-balance">
        {strings.google.expired}
      </p>
      <Button asChild variant="outline">
        <Link to="/login">{strings.google.back}</Link>
      </Button>
    </div>
  )
}
