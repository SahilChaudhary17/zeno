import { endsAfter, isExit } from '@/shared/lib/exit-phrases'

it('ends on a whole exit phrase, with or without the wake phrase', () => {
  for (const said of ['Stop.', 'Hey Zeno, stop', "Okay, that's all!", 'No thanks', 'बस।'])
    expect(isExit(said, false)).toBe(true)
})

it('does not end on a request that merely contains one', () => {
  for (const said of ['Stop the focus timer', 'Add bus stop to my list', 'No, make it 3'])
    expect(isExit(said, true)).toBe(false)
})

it('takes a bare "no" as goodbye only after "Anything else?"', () => {
  expect(isExit('No.', true)).toBe(true)
  expect(isExit('No.', false)).toBe(false)
})

it('ends on several goodbyes said together', () => {
  for (const said of ["That's it, you can stop.", 'दैट्स इट, यू कैन स्टॉप।', 'Okay, thanks. Bye.'])
    expect(isExit(said, false)).toBe(true)
})

it('closes after a request that also says goodbye', () => {
  for (const said of ['Move it to 5:15 and then close your session.', "Add eggs. That's it."])
    expect(endsAfter(said)).toBe(true)
  for (const said of ['Stop the focus timer', 'Add milk and bread', 'Stop.'])
    expect(endsAfter(said)).toBe(false)
})

it('knows the other common ways of saying goodbye', () => {
  for (const said of [
    "That's it. Thank you. You may stop.",
    "That'll be all.",
    "I'm done.",
    'Okay Zeno, good night',
  ])
    expect(isExit(said, false)).toBe(true)
  expect(isExit('Thank you.', true)).toBe(true)
  expect(isExit('Thank you.', false)).toBe(false)
})
