import '@testing-library/jest-dom/vitest'

// Radix (checkbox) measures elements; jsdom has no ResizeObserver.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
}
