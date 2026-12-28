import { CheckCircle2, MoonStar } from 'lucide-react'
import { useState } from 'react'
import { PostcardDialog } from '@/shared/components/postcard-dialog'
import { Button } from '@/shared/components/ui/button'
import { openCloseDay } from '@/shared/lib/close-day-event'
import { strings } from '@/shared/lib/strings'
import type { DaySnapshot } from '@/shared/types/api'

export function CloseDayButton({ day }: { day: DaySnapshot }) {
  const [shown, setShown] = useState<string | null>(null)
  return (
    <>
      <Button
        variant="secondary"
        className="rounded-full"
        onClick={() => (day.closed ? setShown(day.date) : openCloseDay())}
      >
        {day.closed ? <CheckCircle2 /> : <MoonStar />}
        {day.closed ? strings.home.dayClosed : strings.home.closeDay}
      </Button>
      <PostcardDialog date={shown} onClose={() => setShown(null)} />
    </>
  )
}
