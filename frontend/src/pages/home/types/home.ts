import type { DaySnapshot, User } from '@/shared/types/api'

export type Phase = 'dawn' | 'day' | 'dusk' | 'night'

/** What every Home section gets. `now` is minutes since midnight in the user's timezone. */
export interface HomeData {
  day: DaySnapshot
  user: User
  now: number
}
