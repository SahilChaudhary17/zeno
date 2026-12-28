import { BLOCK_SAMPLES, createUtterance } from '@/shared/lib/utterance'

const speech = () => new Float32Array(BLOCK_SAMPLES).fill(0.2)
const silence = () => new Float32Array(BLOCK_SAMPLES)

/** How many blocks of `make` it takes to end, up to `limit`. */
function feed(u: ReturnType<typeof createUtterance>, make: () => Float32Array, limit: number) {
  for (let i = 1; i <= limit; i++) if (u.add(make())) return i
  return null
}

it('ends after the pause, not before', () => {
  const u = createUtterance([speech()], 2500)
  expect(feed(u, speech, 20)).toBeNull()
  expect(feed(u, silence, 24)).toBeNull()
  expect(u.add(silence())).toBe(true)
})

it('waits longer for a command that has not started', () => {
  const u = createUtterance([speech()], 2500)
  expect(feed(u, silence, 100)).toBe(60)
})

it('can wait for a follow-up without a lead-in', () => {
  const u = createUtterance([], 2500, { waitMs: 10_000, leadInMs: 0 })
  expect(feed(u, silence, 200)).toBe(100)
  expect(u.heard()).toBe(false)
  expect(u.clips()).toHaveLength(1)
})

it('cuts long speech into clips Sarvam accepts and caps the whole', () => {
  const u = createUtterance([], 2500)
  expect(feed(u, speech, 2000)).toBe(1200)
  const clips = u.clips()
  expect(clips.length).toBe(5)
  for (const clip of clips) expect(clip.size).toBeLessThanOrEqual(44 + 250 * BLOCK_SAMPLES * 2)
})

it('ends when only quieter background sound is left', () => {
  const murmur = () => new Float32Array(BLOCK_SAMPLES).fill(0.04)
  const u = createUtterance([speech()], 2500)
  expect(feed(u, speech, 20)).toBeNull()
  expect(feed(u, murmur, 100)).toBe(25)
})
