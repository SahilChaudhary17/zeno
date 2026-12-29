// Mirrors the read models in backend/app/services/pages/.

export interface Expense {
  id: number
  date: string
  amount_minor: number
  label: string
  category: string
}

export interface Bill {
  id: number
  name: string
  amount_minor: number
  due_date: string
  paid_at: string | null
  repeats_monthly: boolean
}

export interface Jar {
  id: number
  name: string
  target_minor: number
  saved_minor: number
  monthly_minor: number | null
}

export interface WalletPage {
  today: string
  currency: string
  daily_budget_minor: number | null
  monthly_budget_minor: number | null
  month_spent_minor: number
  today_spent_minor: number
  categories: Record<string, number>
  months: { month: string; spent_minor: number }[]
  expenses: Expense[]
  bills: Bill[]
  jars: Jar[]
}

export interface Progress {
  value: number
  target: number
}

export interface Meal {
  id: number
  date: string
  title: string
}

export interface WorkoutSet {
  id: number
  exercise: string
  muscle: string
  reps: number
  done: boolean
}

export interface HealthPage {
  today: string
  monday: string
  water: Progress
  steps: Progress
  history: { date: string; water: number; steps: number }[]
  sleep: { id: number; date: string; bed: string; wake: string }[]
  sets: WorkoutSet[]
  muscles: Record<string, number>
  food: Record<string, number>
  meals: Meal[]
}

export interface PlanEvent {
  id: number
  date: string
  title: string
  kind: 'trip' | 'birthday' | 'other'
  start: string | null
  end: string | null
  category: string | null
  budget_minor: number | null
  /** Trips only: the day it was marked done. */
  completed_on: string | null
  /** `google`: imported from Google Calendar. */
  source: 'zeno' | 'google'
}

export interface PlanTask {
  id: number
  date: string
  title: string
  done: boolean
  top_three: boolean
}

export interface CalendarPage {
  today: string
  days: string[]
  events: PlanEvent[]
  blocks: { id: number; date: string; start: string; end: string; title: string }[]
  tasks: PlanTask[]
  bills: Bill[]
  birthdays: { person_id: number; name: string; date: string }[]
  upcoming: { date: string; title: string; kind: string }[]
  next_steps: { goal: string; title: string }[]
}

export interface ListItem {
  id: number
  text: string
  done: boolean
  person_id: number | null
  event_id: number | null
  subject_id: number | null
}

export interface Milestone {
  id: number
  title: string
  done: boolean
  done_on: string | null
}

export interface Goal {
  id: number
  name: string
  why: string | null
  notes: string | null
  target_date: string | null
  jar_id: number | null
  habit_id: number | null
  /** The day it was reached; null while still being worked on. */
  completed_on: string | null
  milestones: Milestone[]
  percent: number
  days_left: number | null
  pace_days: number | null
  done_this_month: number
}

export interface GoalsPage {
  today: string
  goals: Goal[]
  jars: { id: number; name: string }[]
  habits: { id: number; name: string }[]
  /** To come, and just over but not yet marked done. */
  trips: (PlanEvent & { packing: ListItem[] })[]
  completed_trips: PlanEvent[]
  week: string[]
  tasks: PlanTask[]
}

export type BookStatus = 'reading' | 'want' | 'read'

export interface ShelfBook {
  id: number
  title: string
  total_pages: number
  current_page: number
  is_current: boolean
  status: BookStatus
  rating: number | null
  notes: string | null
}

export interface FlipCard {
  id: number
  front: string
  back: string
  level: number
  xp: number
}

export interface ReadingPage {
  today: string
  books: ShelfBook[]
  yearly_goal: number | null
  finished_this_year: number
  heat: { date: string; pages: number }[]
  cards: FlipCard[]
  xp: number
}

export interface JournalPage {
  today: string
  entries: { id: number; date: string; text: string }[]
  gratitude: { id: number; date: string; text: string }[]
  moods: { date: string; mood: 'rough' | 'low' | 'okay' | 'good' }[]
  flowers: { date: string; minutes: number }[]
}

export interface WeekStats {
  tasks_done: number
  tasks_total: number
  focus_minutes: number
  habits_percent: number
  avg_steps: number
  avg_sleep_minutes: number
  spent_minor: number
}

export interface ReviewPage {
  week_start: string
  stats: WeekStats
  previous: WeekStats
  currency: string
  days: string[]
  habits: { name: string; done: string[] }[]
  moods: Record<string, 'rough' | 'low' | 'okay' | 'good'>
  gratitude: string[]
  goals: { id: number; name: string; next_step_id: number | null; next_step: string | null }[]
  saved: {
    id: number
    week_start: string
    went_well: string | null
    change_next: string | null
    highlights_json: string[]
    stats_json: WeekStats
  }[]
}

export interface Person {
  id: number
  name: string
  relation: string | null
  birthday: string | null
  birthday_in: number | null
  call_every_days: number | null
  days_since_call: number | null
  call_due: boolean
  gifts: ListItem[]
}

export interface Plant {
  id: number
  name: string
  every_days: number
  days_since: number
  thirsty: boolean
  growth: number | null
  planted_on: string | null
  harvest_days: number | null
  bed_no: number | null
}

export interface PeoplePage {
  today: string
  people: Person[]
  chores: { id: number; title: string; member_ids: number[]; turn: number }[]
  jobs_this_week: Record<string, number>
  lists: { chores: ListItem[]; groceries: ListItem[] }
  plants: Plant[]
}

export type Lifestyle = 'yoga' | 'athlete' | 'garden' | 'student' | 'travel'

export interface TripStop {
  id: number
  day_no: number
  name: string
  stay_minutes: number
  x: number
  y: number
  mode: 'walk' | 'transit' | 'taxi'
}

export interface Trip extends PlanEvent {
  stops: TripStop[]
  routes: Record<string, { km: number; save_km: number }>
  packing: ListItem[]
  bookings: ListItem[]
}

export interface Subject {
  id: number
  name: string
  exam_date: string | null
  weekday: number | null
  class_time: string | null
  days_left: number | null
  readiness: number
  cards: FlipCard[]
}

export interface LifestylePage {
  today: string
  currency: string
  choice: Lifestyle
  flow: string[]
  athlete: { distance: '5k' | '10k' | 'half' | 'marathon'; minutes: number; week: string[] }
  practices: { date: string; kind: string; minutes: number }[]
  beds: Plant[]
  subjects: Subject[]
  homework: ListItem[]
  trips: Trip[]
  phrases: FlipCard[]
}
