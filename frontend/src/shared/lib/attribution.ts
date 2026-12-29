/**
 * Where a visitor came from, and their answer about analytics. Until they accept, the source is
 * held for this tab only; after, the first and latest source are kept for 90 days.
 */

export type Consent = 'granted' | 'denied'

export interface Touch {
  source?: string
  medium?: string
  campaign?: string
  id?: string
  term?: string
  content?: string
  referrer?: string // domain only
}

export interface Touches {
  first: Touch
  last: Touch
}

const CONSENT_KEY = 'zeno.consent'
const TOUCH_KEY = 'zeno.touch' // this tab
const KEPT_KEY = 'zeno.attribution' // 90 days, only after accepting
const KEEP_MS = 90 * 24 * 60 * 60 * 1000
const PARAMS = ['source', 'medium', 'campaign', 'id', 'term', 'content'] as const

/** Storage can be blocked; analytics then simply does without. */
function read<T>(store: () => Storage, key: string): T | null {
  try {
    const value = store().getItem(key)
    return value ? (JSON.parse(value) as T) : null
  } catch {
    return null
  }
}

function write(store: () => Storage, key: string, value: unknown) {
  try {
    if (value === null) store().removeItem(key)
    else store().setItem(key, JSON.stringify(value))
  } catch {
    // blocked or full
  }
}

const local = () => localStorage
const session = () => sessionStorage

/** The browser's "don't track me" signal counts as a refusal. */
export function privacySignal(): boolean {
  return (navigator as Navigator & { globalPrivacyControl?: boolean }).globalPrivacyControl === true
}

export function consent(): Consent | null {
  return privacySignal() ? 'denied' : read<Consent>(local, CONSENT_KEY)
}

export function setConsent(answer: Consent) {
  write(local, CONSENT_KEY, answer)
  if (answer === 'granted') remember()
  else write(local, KEPT_KEY, null)
}

/** Reads the campaign tags off the address, then removes them from it. */
export function captureTouch() {
  const url = new URL(window.location.href)
  const touch: Touch = {}
  for (const name of PARAMS) {
    const value = url.searchParams.get(`utm_${name}`)
    if (value) touch[name] = value.slice(0, 200)
    url.searchParams.delete(`utm_${name}`)
  }
  if (document.referrer) {
    const host = new URL(document.referrer).hostname
    if (host !== url.hostname) touch.referrer = host
  }
  const tagged = Object.keys(touch).length > 0
  // A reload or an untagged return in the same tab keeps what brought them.
  if (tagged || !read(session, TOUCH_KEY)) write(session, TOUCH_KEY, touch)
  window.history.replaceState(window.history.state, '', url)
  if (consent() === 'granted') remember()
}

export function currentTouch(): Touch {
  return read<Touch>(session, TOUCH_KEY) ?? {}
}

function kept(): (Touches & { until: number }) | null {
  const value = read<Touches & { until: number }>(local, KEPT_KEY)
  return value && value.until > Date.now() ? value : null
}

function remember() {
  const touch = currentTouch()
  const held = kept()
  const direct = Object.keys(touch).length === 0
  write(local, KEPT_KEY, {
    first: held?.first ?? touch,
    last: direct && held ? held.last : touch, // a direct return doesn't take the credit
    until: held?.until ?? Date.now() + KEEP_MS,
  })
}

export function keptTouches(): Touches | undefined {
  const held = kept()
  return held ? { first: held.first, last: held.last } : undefined
}
