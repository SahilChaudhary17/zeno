// What ends a hands-free conversation. Only when it is the whole of what was said.

const ALWAYS = [
  'stop',
  'zeno stop',
  'stop listening',
  "that's all",
  'thats all',
  'that is all',
  "that's it",
  'nothing else',
  'no thanks',
  'no thank you',
  'bye',
  'bye bye',
  'goodbye',
  'बस',
  'बस इतना ही',
  'रुको',
  'रुक जाओ',
  'बंद करो',
  'हो गया',
  'कुछ नहीं',
  'नहीं धन्यवाद',
]
// These answer "Anything else?". As an answer to another question they mean something else.
const AFTER_ASKING_MORE = ['no', 'nope', 'no that is all', "no that's all", 'नहीं', 'नही']

export function isExit(said: string, askedMore: boolean): boolean {
  const text = said
    .toLowerCase()
    .replace(/[’]/g, "'")
    .replace(/[.,!?;:।]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    // The wake phrase may have come along: "Hey Zeno, stop".
    .replace(/^(hey|hi|hello) (zeno|xeno|zino|zenno) /, '')
    .replace(/^(ok|okay) /, '')
  return ALWAYS.includes(text) || (askedMore && AFTER_ASKING_MORE.includes(text))
}
