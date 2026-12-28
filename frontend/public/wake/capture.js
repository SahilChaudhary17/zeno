// Posts 100 ms blocks of mono audio from the microphone.
class Capture extends AudioWorkletProcessor {
  constructor() {
    super()
    this.block = new Float32Array(sampleRate / 10)
    this.filled = 0
  }
  process(inputs) {
    const input = inputs[0][0]
    if (!input) return true
    for (const sample of input) {
      // The processor can overshoot slightly; the spotter rejects anything outside -1..1.
      this.block[this.filled++] = Math.max(-1, Math.min(1, sample))
      if (this.filled === this.block.length) {
        this.port.postMessage(this.block.slice())
        this.filled = 0
      }
    }
    return true
  }
}
registerProcessor('capture', Capture)
