import { isExit } from '@/shared/lib/exit-phrases'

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
