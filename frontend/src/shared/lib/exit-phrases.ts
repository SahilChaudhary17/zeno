// What ends a hands-free conversation.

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
  'stop it',
  'stop now',
  'you can stop',
  'you can stop now',
  "that's it for now",
  'close session',
  'close the session',
  'close your session',
  'end session',
  'दैट्स इट',
  'यू कैन स्टॉप',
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

// Said alongside an exit phrase, without meaning anything by themselves.
const FILLER = ['ok', 'okay', 'thanks', 'thank you', 'zeno', 'hey zeno']
// A request that ends by also asking to close: "move it to 5 and close your session".
const AND_CLOSE =
  /\b(and|then)( then)? (you can stop|stop listening|close (your |the |this )?session)[\s.!]*$/i

/** The sentence's parts, each tidied for comparing. */
function parts(said: string): string[] {
  return said
    .toLowerCase()
    .replace(/[’]/g, "'")
    .split(/[.,!?;:।]/)
    .map((part) =>
      part
        .replace(/\s+/g, ' ')
        .trim()
        // The wake phrase may have come along: "Hey Zeno stop".
        .replace(/^(hey|hi|hello) (zeno|xeno|zino|zenno) /, '')
        .replace(/^(ok|okay) /, ''),
    )
    .filter(Boolean)
}

/** Nothing but goodbye: there is nothing else to act on. */
export function isExit(said: string, askedMore: boolean): boolean {
  const ends = askedMore ? [...ALWAYS, ...AFTER_ASKING_MORE] : ALWAYS
  const meant = parts(said).filter((part) => !FILLER.includes(part))
  // "No, that is all" is split at its comma.
  return meant.length > 0 && meant.every((part) => ends.includes(part))
}

/** A request that also says goodbye: act on it, then close. */
export function endsAfter(said: string): boolean {
  const last = parts(said).at(-1) ?? ''
  return AND_CLOSE.test(said) || (parts(said).length > 1 && ALWAYS.includes(last))
}
