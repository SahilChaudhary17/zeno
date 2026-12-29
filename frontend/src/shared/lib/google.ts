import { API_BASE } from '@/globals'

export type GoogleIntent = 'signin' | 'link' | 'reauth' | 'calendar'

/** Where the browser goes to start a Google sign-in. The server runs the whole flow. */
export function googleStartUrl(intent: GoogleIntent): string {
  return `${API_BASE}/auth/google/start?intent=${intent}`
}
