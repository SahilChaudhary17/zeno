// One spoken command, collected from 100 ms blocks of mono audio.

export const SAMPLE_RATE = 16_000
export const BLOCK_SAMPLES = SAMPLE_RATE / 10
export const SPEECH_LEVEL = 0.02
// Once someone has spoken up, much quieter sound is the room, not them.
const VOICE_SHARE = 0.2
const MAX_GATE = 0.07 // so one bang can't make ordinary speech count as quiet
const BREATH = 7 // a pause that is safe to cut at
const MIN_SEGMENT = 120
const MAX_SEGMENT = 250 // Sarvam's REST transcription takes up to 30 s
const MAX_BLOCKS = 1200 // 2 minutes, so the upload stays under the host's request limit

export const loudness = (block: Float32Array) =>
  Math.sqrt(block.reduce((sum, v) => sum + v * v, 0) / block.length)

/**
 * `before` is what was heard up to the wake phrase, so words said in the same breath are kept.
 * `add` returns true once the command has ended.
 */
export function createUtterance(
  before: Float32Array[],
  pauseMs: number,
  // After a wake phrase: its last half second is not the command, which gets 6 s to start.
  { waitMs = 6000, leadInMs = 500 } = {},
) {
  const segments: { blocks: Float32Array[]; spoken: boolean }[] = []
  let current = { blocks: [...before], spoken: true }
  let total = before.length
  let after = 0
  let quiet = 0
  let spoke = false
  let loudest = Math.max(0, ...before.map(loudness))

  return {
    add(block: Float32Array): boolean {
      const level = loudness(block)
      loudest = Math.max(loudest, level)
      const loud = level > Math.max(SPEECH_LEVEL, Math.min(MAX_GATE, loudest * VOICE_SHARE))
      current.blocks.push(block)
      total++
      after++
      quiet = loud ? 0 : quiet + 1
      if (loud) {
        current.spoken = true
        if (after > leadInMs / 100) spoke = true
      }
      if (spoke ? quiet >= pauseMs / 100 : after >= waitMs / 100) return true
      if (total >= MAX_BLOCKS) return true
      const length = current.blocks.length
      if (length >= MAX_SEGMENT || (length >= MIN_SEGMENT && quiet >= BREATH)) {
        segments.push(current)
        current = { blocks: [], spoken: false }
      }
      return false
    },
    /** Whether anything was said after the lead-in. */
    heard: () => spoke,
    /** WAV clips in order. Silent ones are left out: they would only cost voice time. */
    clips(): Blob[] {
      return [...segments, current].filter((s) => s.spoken).map((s) => wav(s.blocks))
    },
  }
}

export function wav(blocks: Float32Array[]): Blob {
  const samples = blocks.reduce((n, b) => n + b.length, 0)
  const view = new DataView(new ArrayBuffer(44 + samples * 2))
  const text = (at: number, s: string) =>
    [...s].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)))
  text(0, 'RIFF')
  view.setUint32(4, 36 + samples * 2, true)
  text(8, 'WAVEfmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true) // PCM
  view.setUint16(22, 1, true) // mono
  view.setUint32(24, SAMPLE_RATE, true)
  view.setUint32(28, SAMPLE_RATE * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  text(36, 'data')
  view.setUint32(40, samples * 2, true)
  let at = 44
  for (const block of blocks)
    for (const v of block) {
      view.setInt16(at, Math.max(-1, Math.min(1, v)) * 0x7fff, true)
      at += 2
    }
  return new Blob([view], { type: 'audio/wav' })
}
