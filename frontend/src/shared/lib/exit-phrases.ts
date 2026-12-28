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
  'you may stop',
  'you may stop now',
  'you can go',
  'you may go',
  'that will be all',
  "that'll be all",
  'that would be all',
  "that's enough",
  "i'm done",
  'i am done',
  "we're done",
  'we are done',
  'all done',
  'nothing more',
  'see you',
  'see you later',
  'talk later',
  'good night',
  'stop zeno',
  'बस करो',
  'अब बस',
  'बाय',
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
const AFTER_ASKING_MORE = [
  'nothing',
  'done',
  'no more',
  'no',
  'nope',
  'no that is all',
  "no that's all",
  'नहीं',
  'नही',
]

// Said alongside an exit phrase, without meaning anything by themselves.
const THANKS = ['thanks', 'thank you']
const FILLER = [
  ...THANKS,
  'ok',
  'okay',
  'alright',
  'all right',
  'great',
  'cool',
  'perfect',
  'zeno',
  'hey zeno',
]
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
        .replace(/^(hey|hi|hello|ok|okay|yo) (zeno|xeno|zino|zenno) /, '')
        .replace(/^(ok|okay) /, ''),
    )
    .filter(Boolean)
}

/** Nothing but goodbye: there is nothing else to act on. */
export function isExit(said: string, askedMore: boolean): boolean {
  const ends = askedMore ? [...ALWAYS, ...AFTER_ASKING_MORE] : ALWAYS
  const meant = parts(said).filter((part) => !FILLER.includes(part))
  // Only thanks, in answer to "Anything else?", is a goodbye too.
  if (askedMore && !meant.length) return parts(said).some((part) => THANKS.includes(part))
  // "No, that is all" is split at its comma.
  return meant.length > 0 && meant.every((part) => ends.includes(part))
}

/** A request that also says goodbye: act on it, then close. */
export function endsAfter(said: string): boolean {
  const last = parts(said).at(-1) ?? ''
  return AND_CLOSE.test(said) || (parts(said).length > 1 && ALWAYS.includes(last))
}

const STOP = ['stop', 'zeno stop', 'stop zeno', 'stop listening', 'bye', 'goodbye', 'रुको', 'बंद करो']

/** Leaving a set of questions takes a plain stop: "nothing" or "all done" may be the answer. */
export function isStop(said: string): boolean {
  const meant = parts(said).filter((part) => !FILLER.includes(part))
  return meant.length > 0 && meant.every((part) => STOP.includes(part))
}
