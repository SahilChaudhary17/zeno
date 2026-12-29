import { GoogleMark } from '@/shared/components/google/google-mark'
import { Button } from '@/shared/components/ui/button'
import { googleStartUrl, type GoogleIntent } from '@/shared/lib/google'
import { cn } from '@/shared/lib/utils'

interface GoogleButtonProps {
  intent?: GoogleIntent
  label: string
  className?: string
}

/** A plain link to the server, so no Google script runs in the page. */
export function GoogleButton({ intent = 'signin', label, className }: GoogleButtonProps) {
  return (
    <Button asChild variant="outline" className={cn('w-full', className)}>
      <a href={googleStartUrl(intent)}>
        <GoogleMark />
        {label}
      </a>
    </Button>
  )
}
