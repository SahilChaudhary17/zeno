// The browser's own pop-up, for when Zeno's tab is open but not being looked at. No service is
// involved: it only works while the tab lives.

/** Phones only allow this from a service worker, and suspend background tabs anyway. */
export function canNotify() {
  return 'Notification' in window && !/android|iphone|ipad|ipod/i.test(navigator.userAgent)
}

/** Returns false if nothing was shown. */
export function systemNotify(id: number, title: string, body: string, onClick: () => void) {
  if (!canNotify() || Notification.permission !== 'granted') return false
  try {
    // The tag stops two open tabs from showing the same one twice.
    const shown = new Notification(title, { body, tag: `zeno-${id}`, icon: '/favicon.svg' })
    shown.onclick = () => {
      window.focus()
      shown.close()
      onClick()
    }
    return true
  } catch {
    return false
  }
}
