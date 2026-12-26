// Mirrors backend/app/custom_types/. Change both in one commit.

export interface User {
  id: number
  email: string
  role: 'user' | 'admin'
  display_name: string
  country: string
  timezone: string
  locale: string
  currency: string
  telemetry_consent: boolean
  onboarded: boolean
}

interface UserSettings {
  wake_word_enabled: boolean
  spoken_replies: boolean
  voice: string | null
  reply_language: string
  close_day_time: string
  quiet_start: string
  quiet_end: string
  notification_prefs_json: Record<string, unknown>
  targets_json: Record<string, unknown>
}

export interface MeResponse {
  user: User
  settings: UserSettings
}

export interface Country {
  code: string
  currency: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface SignupRequest extends LoginRequest {
  display_name: string
  country: string
  timezone: string
  accept_terms: boolean
  age_confirmed: boolean
}

export interface ApiError {
  error: { code: string; message: string }
}

export interface OnboardingRequest {
  display_name: string
  timezone: string
  water_glasses?: number
  steps?: number
  daily_budget_minor?: number
  book?: { title: string; total_pages: number }
  close_day_time?: string
  quiet_start?: string
  quiet_end?: string
  wake_word_enabled?: boolean
  telemetry_consent?: boolean
}

export type Mood = 'rough' | 'low' | 'okay' | 'good'

export interface Block {
  id: number
  date: string
  start: string
  end: string
  title: string
  kind: 'focus' | 'habit' | 'free' | 'event'
}

export interface Task {
  id: number
  date: string
  title: string
  top_three: boolean
  done: boolean
}

interface Habit {
  id: number
  name: string
  target_per_week: number
  done_dates: string[]
}

interface Progress {
  value: number
  target: number
}

export interface DaySnapshot {
  date: string
  blocks: Block[]
  tomorrow: Block[]
  tasks: Task[]
  overdue_tasks: Task[]
  habits: Habit[]
  water: Progress
  steps: Progress
  focus: { minutes: number; sessions: number }
  book: { title: string; total_pages: number; current_page: number } | null
  money: { currency: string; budget_minor: number | null; spent_minor: number }
  bills: { id: number; name: string; amount_minor: number; currency: string; due_date: string }[]
  events: { id: number; date: string; title: string; kind: 'trip' | 'birthday' | 'other' }[]
  notes: { id: number; text: string; created_at: string }[]
  mood: Mood | null
  history: { date: string; focus_minutes: number; mood: Mood | null }[]
}
