// Rebuilds frontend/public/wake/model.{data,json} from the official sherpa-onnx release.
// Model: sherpa-onnx-kws-zipformer-zh-en-3M-2025-12-20, int8, Apache-2.0.
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const NAME = 'sherpa-onnx-kws-zipformer-zh-en-3M-2025-12-20'
const URL_ = `https://github.com/k2-fsa/sherpa-onnx/releases/download/kws-models/${NAME}.tar.bz2`
const V = 'epoch-13-avg-2-chunk-16-left-64'
// [name the spotter expects, file in the release, sha256]
const FILES = [
  ['/encoder.onnx', `encoder-${V}.int8.onnx`, '408bbd740838c42d5bf6d1c5b80b3c88b616c7860b92d980328b5b068c76ae48'],
  ['/decoder.onnx', `decoder-${V}.onnx`, '63a22dd60f40fff082ac3e09afa507f6787da36df76ded2fbe145fa233e22c21'],
  ['/joiner.onnx', `joiner-${V}.int8.onnx`, '190d4067b4cc20b72a42a1916e69d92052000fb7051a427ebb1bc72a69207dc1'],
  ['/tokens.txt', 'tokens.txt', '2d3f32311f9b692b964da3c90e830258d3e78e013cb0c992dbfb15cd5a1a71b0'],
]

const work = fs.mkdtempSync(path.join(os.tmpdir(), 'wake-model-'))
const response = await fetch(URL_)
if (!response.ok) throw new Error(`download failed: ${response.status}`)
fs.writeFileSync(path.join(work, 'model.tar.bz2'), Buffer.from(await response.arrayBuffer()))
execFileSync('tar', ['-xjf', 'model.tar.bz2'], { cwd: work })

let at = 0
const parts = []
const files = FILES.map(([filename, source, sha256]) => {
  const bytes = fs.readFileSync(path.join(work, NAME, source))
  const actual = createHash('sha256').update(bytes).digest('hex')
  if (actual !== sha256) throw new Error(`${source} has changed: ${actual}`)
  parts.push(bytes)
  return { filename, start: at, end: (at += bytes.length) }
})
const out = path.join(import.meta.dirname, '../frontend/public/wake')
fs.writeFileSync(path.join(out, 'model.data'), Buffer.concat(parts))
fs.writeFileSync(path.join(out, 'model.json'), JSON.stringify({ files, remote_package_size: at }))
fs.rmSync(work, { recursive: true, force: true })
console.log(`wrote ${at} bytes to ${out}`)
