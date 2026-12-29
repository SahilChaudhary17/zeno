import { strings } from '@/shared/lib/strings'

/** "or" between signing in with Google and with email. */
export function OrDivider() {
  return (
    <div className="flex items-center gap-3 text-xs text-muted-foreground uppercase">
      <span className="h-px flex-1 bg-border" />
      {strings.google.or}
      <span className="h-px flex-1 bg-border" />
    </div>
  )
}
