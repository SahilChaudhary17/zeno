// Mirrors backend/app/custom_types/. Change both in one commit.
import type { Weekday } from '@/shared/lib/weekdays'

export interface User {
  id: number
  email: string
  role: 'user' | 'admin'
  display_name: string
  nickname: string | null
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

/** What a Google sign-in is waiting on: the existing account's password, or the rest of a new
 * account. */
export interface GooglePending {
  kind: 'link' | 'signup'
  email: string
  name: string | null
}

/** A new account from Google. The email comes from Google, not from here. */
export interface GoogleSignupRequest {
  display_name: string
  country: string
  timezone: string
  accept_terms: boolean
  age_confirmed: boolean
}

export interface GoogleCalendarItem {
  id: number
  name: string
  /** Google's calendar ID: tells apart two calendars with the same name. */
  address: string
  color: string | null
  primary: boolean
  selected: boolean
}

export interface GoogleCalendarStatus {
  available: boolean
  connected: boolean
  email: string | null
  status: 'active' | 'reconnect' | null
  last_synced_at: string | null // UTC
  failed: boolean
  /** Sarvam sorts newly imported events into categories, from their titles. */
  auto_categorise: boolean
  calendars: GoogleCalendarItem[]
}

export interface GoogleSyncResult {
  added: number
  updated: number
  removed: number
  skipped: 'not_connected' | 'reconnect' | 'recent' | 'running' | null
}

export type EventSource = 'zeno' | 'google'

export interface SignInMethods {
  password: boolean
  google_email: string | null
  google_available: boolean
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

/** An event with a start time, as the home timeline draws it. */
export interface Meeting {
  id: number
  date: string
  start: string
  end: string
  title: string
  kind: 'trip' | 'birthday' | 'other'
  category: string | null
  source: EventSource
}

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
  estimate_minutes: number | null
  category: 'work' | 'money' | 'health' | 'life' | 'home' | null
}

export interface Habit {
  id: number
  name: string
  target_per_week: number
  done_dates: string[]
  streak: number
  /** The days it is for, `mon`…`sun`; empty: any days. */
  weekdays: Weekday[]
  /** Meant for the snapshot's date. */
  due: boolean
}

interface Progress {
  value: number
  target: number
}

/** The one focus timer, kept by the server. Paused when not running. */
export interface FocusTimer {
  id: string
  date: string // the day it counts toward
  minutes: number // the whole length
  running: boolean
  left_seconds: number
  ends_at: string | null // UTC, while running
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
  focus: { minutes: number; sessions: number; timer: FocusTimer | null }
  book: { id: number; title: string; total_pages: number; current_page: number } | null
  money: { currency: string; budget_minor: number | null; spent_minor: number }
  bills: { id: number; name: string; amount_minor: number; currency: string; due_date: string }[]
  events: {
    id: number
    date: string
    title: string
    kind: 'trip' | 'birthday' | 'other'
    start: string | null
    end: string | null
    category: string | null
    source: EventSource
  }[]
  meetings: Meeting[] // timed events on `date`, by start
  notes: { id: number; text: string; created_at: string }[]
  mood: Mood | null
  gratitude: { id: number; text: string }[]
  closed: boolean
  score: number
  streak: { current: number; longest: number }
  history: { date: string; focus_minutes: number; mood: Mood | null }[]
}

export interface ExecutedItem {
  execution_id: string
  tool: string
  summary: string
}

export interface RejectedItem {
  tool: string
  code: string
  reason: string
}

export interface CompanionResponse {
  request_id: string
  outcome: 'executed' | 'clarify' | 'answer' | 'unsupported' | 'failed' | 'quota_exceeded'
  transcript: string | null
  reply_text: string
  executed: ExecutedItem[]
  rejected: RejectedItem[]
  batch_id: string | null
  follow_up: string | null
  flow?: string | null // "close_day:<step>"
}

export type CloseDayStep = 'leftovers' | 'grateful' | 'day' | 'tomorrow'

export interface CloseDayReply {
  response: CompanionResponse
  date: string
  step: CloseDayStep | 'done'
  leftovers: Task[]
}

export interface Postcard {
  date: string
  closed: boolean
  tasks_done: number
  tasks_total: number
  habits_done: number
  habits_total: number
  focus_minutes: number
  blocks: number
  water: number
  water_target: number
  steps: number
  pages_read: number
  spent_minor: number
  currency: string
  gratitude: string[]
  score: number
  streak: number
}

export type NotificationKind =
  'reminder' | 'block' | 'close_day' | 'bill' | 'water' | 'streak' | 'focus'

export interface NotificationItem {
  id: number
  kind: NotificationKind
  title: string
  body: string
  link: string
  due_at: string // UTC
  read: boolean
}

export interface NotificationList {
  items: NotificationItem[]
  unread: number
  next_at: string | null
  prefs: Record<NotificationKind, boolean>
}

export interface ActivityItem {
  execution_id: string
  batch_id: string
  tool: string
  summary: string
  status: 'executed' | 'undone'
  source: 'llm' | 'ui'
  created_at: string
}

/** `reply` is set instead of `transcript` when the turn stops at speech to text. */
export interface Transcription {
  language?: string | null
  transcript: string | null
  reply: CompanionResponse | null
}

export interface WakeKeyword {
  label: string
  sounds: string[]
}

export interface VoiceConfig {
  wake_word_enabled: boolean
  keywords: WakeKeyword[]
  pause_ms: number
}

export interface Speech {
  text: string
  audio: string // base64
  mime: string
  asks_more: boolean
}
