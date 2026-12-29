import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { openHome, serveHome } from '@/pages/home/test-utils'
import { addDays } from '@/shared/lib/format'
import type { Task } from '@/shared/types/api'

function gym(date: string, extra: Partial<Task> = {}): Task {
  return {
    id: 4,
    date,
    title: 'Gym',
    top_three: true,
    done: false,
    estimate_minutes: 45,
    category: 'health',
    ...extra,
  }
}

const serve = (tasks: (date: string) => Task[]) => serveHome((date) => ({ tasks: tasks(date) }))

async function openEdit(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole('button', { name: 'Edit Gym' }))
  return within(await screen.findByRole('dialog'))
}

afterEach(() => vi.unstubAllGlobals())

test('the edit dialog starts from the task', async () => {
  const user = userEvent.setup()
  const api = serve((date) => [gym(date)])
  openHome()
  const dialog = await openEdit(user)
  expect(dialog.getByLabelText('What needs doing?')).toHaveValue('Gym')
  expect(dialog.getByLabelText('Day')).toHaveValue(api.today())
  expect(dialog.getByLabelText('Estimate (minutes)')).toHaveValue(45)
  expect(dialog.getByLabelText('Category')).toHaveValue('health')
  expect(dialog.getByLabelText('Put in my top three')).toBeChecked()
})

test('saving sends the whole form as task.update, with a new day', async () => {
  const user = userEvent.setup()
  const api = serve((date) => [gym(date)])
  openHome()
  const dialog = await openEdit(user)
  const later = addDays(api.today(), 3)

  const title = dialog.getByLabelText('What needs doing?')
  await user.clear(title)
  await user.type(title, 'Leg day')
  const day = dialog.getByLabelText('Day')
  await user.clear(day)
  await user.type(day, later)
  await user.selectOptions(dialog.getByLabelText('Category'), 'life')
  await user.click(dialog.getByRole('button', { name: 'Save' }))

  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({
    tool: 'task.update',
    args: {
      task_ref: 4,
      title: 'Leg day',
      date: later,
      minutes: 45,
      category: 'life',
      top_three: true,
    },
  })
})

test('emptying the estimate and choosing no category send the remove values', async () => {
  const user = userEvent.setup()
  const api = serve((date) => [gym(date)])
  openHome()
  const dialog = await openEdit(user)
  await user.clear(dialog.getByLabelText('Estimate (minutes)'))
  await user.selectOptions(dialog.getByLabelText('Category'), '')
  await user.click(dialog.getByLabelText('Put in my top three'))
  await user.click(dialog.getByRole('button', { name: 'Save' }))

  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0].args).toMatchObject({ minutes: 0, category: 'none', top_three: false })
})

test('a task with no estimate or category opens with them empty', async () => {
  const user = userEvent.setup()
  serve((date) => [gym(date, { estimate_minutes: null, category: null, top_three: false })])
  openHome()
  const dialog = await openEdit(user)
  expect(dialog.getByLabelText('Estimate (minutes)')).toHaveValue(null)
  expect(dialog.getByLabelText('Category')).toHaveValue('')
  expect(dialog.getByLabelText('Put in my top three')).not.toBeChecked()
})

test('the add dialog has no day field and still creates for today', async () => {
  const user = userEvent.setup()
  const api = serve(() => [])
  openHome()
  const empty = await screen.findByText(/No tasks/i)
  const card = empty.closest('[data-slot="card"]') as HTMLElement
  // The card's quick-add submit is also "Add"; this one opens the dialog.
  const adds = within(card).getAllByRole('button', { name: /Add/ })
  await user.click(adds.find((b) => b.getAttribute('aria-haspopup') === 'dialog')!)
  const dialog = within(await screen.findByRole('dialog'))
  expect(dialog.queryByLabelText('Day')).not.toBeInTheDocument()
  await user.type(dialog.getByLabelText('What needs doing?'), 'Call the bank')
  await user.click(dialog.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({
    tool: 'task.create',
    args: { title: 'Call the bank', date: api.today(), top_three: false },
  })
})

test('ticking a done task reopens it', async () => {
  const user = userEvent.setup()
  const api = serve((date) => [gym(date, { done: true })])
  openHome()
  await user.click(await screen.findByRole('checkbox', { name: 'Gym' }))
  await waitFor(() => expect(api.sent).toHaveLength(1))
  expect(api.sent[0]).toMatchObject({ tool: 'task.uncomplete', args: { task_ref: 4 } })
})
