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
