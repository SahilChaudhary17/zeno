import { GoogleMark } from '@/shared/components/google/google-mark'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'

/** Marks an event imported from Google Calendar. */
export function FromGoogle({ className }: { className?: string }) {
  const label = strings.googleCalendar.fromGoogle
  return (
    <span
      role="img"
      aria-label={label}
      title={label}
      className={cn('inline-flex shrink-0', className)}
    >
      <GoogleMark className="size-3.5" />
    </span>
  )
}
