/**
 * Product events (§12). `EventProps` is the allow-list, mirrored in
 * backend/app/custom_types/telemetry.py. Nothing is queued unless the signed-in user agreed.
 */
import { API_BASE } from '@/globals'
import { keptTouches } from '@/shared/lib/attribution'

export interface EventProps {
  app_opened: { installed: boolean }
  page_viewed: { page: string }
}

const FLUSH_MS = 10_000
const BATCH = 20
const IDLE_MS = 30 * 60 * 1000 // a new session after this much quiet, as in GA4
const VERSION = '0.1.0'

let enabled = false
let queue: { id: string; name: string; props: object }[] = []
let touchesSent = false
let sessionId = ''
let lastAt = 0

function session(): string {
  if (!sessionId || Date.now() - lastAt > IDLE_MS) sessionId = crypto.randomUUID()
  lastAt = Date.now()
  return sessionId
}

/** `keepalive` outlives a closing page and, unlike `sendBeacon`, carries the CSRF header. */
export function post(path: string, body: unknown) {
  void fetch(`${API_BASE}${path}`, {
    method: 'POST',
    keepalive: true,
    credentials: 'include',
    headers: { 'X-Zeno-CSRF': '1', 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }).catch(() => {}) // analytics never gets in the way
}

export function flush() {
  if (!enabled) return
  const touches = touchesSent ? undefined : keptTouches()
  if (queue.length === 0 && !touches) return
  touchesSent ||= !!touches
  const events = queue.slice(0, BATCH)
  queue = queue.slice(BATCH)
  post('/telemetry/batch', { session_id: session(), app_version: VERSION, events, touches })
}

export function track<E extends keyof EventProps>(name: E, props: EventProps[E]) {
  if (!enabled) return
  queue.push({ id: crypto.randomUUID(), name, props })
  if (queue.length >= BATCH) flush()
}

export function setTracking(on: boolean) {
  enabled = on
  if (!on) {
    queue = []
    touchesSent = false
  }
}

/** Errors are reported without content, whatever the analytics answer (§12.1). */
export function reportErrors() {
  let left = 5 // per page load, so a loop can't flood
  const send = (message: string) => {
    if (left-- <= 0 || !message) return
    const route = window.location.pathname.replace(/[^a-z/-]/gi, '').toLowerCase()
    post('/telemetry/error', {
      message: message.slice(0, 500),
      route: route.slice(0, 40) || '/',
      app_version: VERSION,
    })
  }
  window.addEventListener('error', (event) => send(event.message))
  window.addEventListener('unhandledrejection', (event) => {
    const reason = event.reason as Error | undefined
    send(reason?.name ? `${reason.name}: ${reason.message}` : 'Unhandled rejection')
  })
  window.setInterval(flush, FLUSH_MS)
  window.addEventListener('pagehide', flush)
}
