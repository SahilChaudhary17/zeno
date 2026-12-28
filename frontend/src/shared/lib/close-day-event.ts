/** Any button may ask for the close-the-day talk; the companion, which holds it, listens. */
export const CLOSE_DAY_EVENT = 'zeno:close-day'

export function openCloseDay() {
  window.dispatchEvent(new Event(CLOSE_DAY_EVENT))
}
