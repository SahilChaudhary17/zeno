import {
  CalendarClock,
  GlassWater,
  History,
  ListTodo,
  NotebookPen,
  Plane,
  Plus,
  Search,
  Undo2,
  Wallet,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router'
import { toast } from 'sonner'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/shared/components/ui/dialog'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { NativeSelect } from '@/shared/components/ui/native-select'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/shared/components/ui/sheet'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useApi } from '@/shared/hooks/use-api'
import { useAuth } from '@/shared/hooks/use-auth'
import { useDay } from '@/shared/hooks/use-day'
import { useTool } from '@/shared/hooks/use-tool'
import { errorMessage } from '@/shared/lib/error-message'
import { minorDigits } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { ActivityItem } from '@/shared/types/api'

type QuickKind = 'task' | 'water' | 'note' | 'expense' | 'block' | 'event'

const QUICK_KINDS: { id: QuickKind; label: string; icon: typeof ListTodo }[] = [
  { id: 'task', label: 'Task', icon: ListTodo },
  { id: 'water', label: 'Water', icon: GlassWater },
  { id: 'note', label: 'Note', icon: NotebookPen },
  { id: 'expense', label: 'Expense', icon: Wallet },
  { id: 'block', label: 'Block', icon: CalendarClock },
  { id: 'event', label: 'Event', icon: Plane },
]

export function QuickAddDialog({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { user } = useAuth()
  const { day } = useDay()
  const { run, pending } = useTool()
  const [kind, setKind] = useState<QuickKind>('task')
  const [title, setTitle] = useState('')
  const [amount, setAmount] = useState('')
  const [category, setCategory] = useState('food')
  const [glasses, setGlasses] = useState('1')
  const [start, setStart] = useState('10:00')
  const [end, setEnd] = useState('11:00')
  const [date, setDate] = useState('')
  const [eventKind, setEventKind] = useState('other')
  const [topThree, setTopThree] = useState(false)

  const today = day?.date ?? ''
  const currency = user?.currency ?? 'USD'
  const digits = minorDigits(currency)

  const handleOpenChange = (next: boolean) => {
    if (next) {
      setTitle('')
      setAmount('')
      setGlasses('1')
      setDate(today)
      setTopThree(false)
    }
    onOpenChange(next)
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (!today) return
    let ok = false
    if (kind === 'task') {
      ok = await run('task.create', {
        title: title.trim(),
        date: date || today,
        top_three: topThree,
      })
    } else if (kind === 'water') {
      ok = await run('water.add', { glasses: Number(glasses) || 1 })
    } else if (kind === 'note') {
      ok = await run('note.add', { text: title.trim() })
    } else if (kind === 'expense') {
      ok = await run('expense.add', {
        amount_minor: Math.round(Number(amount) * 10 ** digits),
        label: title.trim(),
        category,
        date: date || today,
      })
    } else if (kind === 'block') {
      ok = await run('block.create', {
        title: title.trim(),
        date: date || today,
        start,
        end,
        kind: 'focus',
      })
    } else if (kind === 'event') {
      ok = await run('event.create', {
        title: title.trim(),
        date: date || today,
        kind: eventKind,
      })
    }
    if (ok) onOpenChange(false)
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Plus className="size-4" />
            {strings.nav.quickAdd}
          </DialogTitle>
          <DialogDescription>Add something to your day through Zeno.</DialogDescription>
        </DialogHeader>
        <ToggleGroup
          type="single"
          variant="outline"
          value={kind}
          onValueChange={(v) => v && setKind(v as QuickKind)}
          className="flex flex-wrap justify-start gap-1"
        >
          {QUICK_KINDS.map(({ id, label, icon: Icon }) => (
            <ToggleGroupItem key={id} value={id} size="sm" className="gap-1.5 px-2.5">
              <Icon className="size-3.5" />
              {label}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
        <form onSubmit={submit} className="flex flex-col gap-3">
          {kind === 'water' ? (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="qa-glasses">Glasses</Label>
              <Input
                id="qa-glasses"
                type="number"
                min={1}
                max={10}
                value={glasses}
                onChange={(e) => setGlasses(e.target.value)}
                required
              />
            </div>
          ) : (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="qa-title">
                {kind === 'note' ? 'Note' : kind === 'expense' ? strings.forms.label : 'Title'}
              </Label>
              <Input
                id="qa-title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                maxLength={kind === 'note' ? 500 : 120}
                required
                autoFocus
              />
            </div>
          )}

          {kind === 'expense' && (
            <div className="grid grid-cols-2 gap-3">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="qa-amount">
                  {strings.forms.amount} ({currency})
                </Label>
                <Input
                  id="qa-amount"
                  type="number"
                  step={digits === 0 ? 1 : 10 ** -digits}
                  min={digits === 0 ? 1 : 0.01}
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  required
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="qa-cat">{strings.forms.expenseCategory}</Label>
                <NativeSelect
                  id="qa-cat"
                  className="w-full"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                >
                  {Object.entries(strings.forms.expenseCategories).map(([v, label]) => (
                    <option key={v} value={v}>
                      {label}
                    </option>
                  ))}
                </NativeSelect>
              </div>
            </div>
          )}

          {kind === 'block' && (
            <div className="grid grid-cols-2 gap-3">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="qa-start">{strings.forms.start}</Label>
                <Input
                  id="qa-start"
                  type="time"
                  value={start}
                  onChange={(e) => setStart(e.target.value)}
                  required
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="qa-end">{strings.forms.end}</Label>
                <Input
                  id="qa-end"
                  type="time"
                  value={end}
                  onChange={(e) => setEnd(e.target.value)}
                  required
                />
              </div>
            </div>
          )}

          {kind === 'event' && (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="qa-event-kind">{strings.forms.kind}</Label>
              <NativeSelect
                id="qa-event-kind"
                className="w-full"
                value={eventKind}
                onChange={(e) => setEventKind(e.target.value)}
              >
                {Object.entries(strings.forms.kinds).map(([v, label]) => (
                  <option key={v} value={v}>
                    {label}
                  </option>
                ))}
              </NativeSelect>
            </div>
          )}

          {(kind === 'task' || kind === 'expense' || kind === 'block' || kind === 'event') && (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="qa-date">{strings.forms.date}</Label>
              <Input
                id="qa-date"
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
              />
            </div>
          )}

          {kind === 'task' && (
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={topThree}
                onChange={(e) => setTopThree(e.target.checked)}
              />
              {strings.forms.topThree}
            </label>
          )}

          <DialogFooter>
            <Button type="submit" disabled={pending}>
              {strings.save}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

interface NavItem {
  to: string
  label: string
}

export function CommandPaletteDialog({
  open,
  onOpenChange,
  navItems,
  onQuickAdd,
  onOpenActivity,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  navItems: NavItem[]
  onQuickAdd: () => void
  onOpenActivity: () => void
}) {
  const navigate = useNavigate()
  const { run } = useTool()
  const [query, setQuery] = useState('')

  const handleOpenChange = (next: boolean) => {
    if (next) setQuery('')
    onOpenChange(next)
  }

  const actions = useMemo(
    () => [
      {
        id: 'act-add',
        label: 'Quick add item',
        hint: 'Task, water, note, expense, block or event',
        run: () => onQuickAdd(),
      },
      {
        id: 'act-water',
        label: 'Log 1 glass of water',
        hint: 'water.add',
        run: () => void run('water.add', { glasses: 1 }),
      },
      {
        id: 'act-activity',
        label: 'Open activity & undo log',
        hint: 'Recent actions',
        run: () => onOpenActivity(),
      },
      ...navItems.map((n) => ({
        id: `nav-${n.to}`,
        label: `Go to ${n.label}`,
        hint: n.to,
        run: () => navigate(n.to),
      })),
    ],
    [navItems, navigate, onQuickAdd, onOpenActivity, run],
  )

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return actions
    return actions.filter(
      (a) => a.label.toLowerCase().includes(q) || a.hint.toLowerCase().includes(q),
    )
  }, [actions, query])

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="p-0 sm:max-w-md">
        <DialogHeader className="sr-only">
          <DialogTitle>{strings.nav.search}</DialogTitle>
          <DialogDescription>Jump to a page or run an action.</DialogDescription>
        </DialogHeader>
        <div className="flex items-center gap-2 border-b px-3 py-2.5">
          <Search className="size-4 text-muted-foreground" />
          <Input
            placeholder="Search pages and actions… (Ctrl+K)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            autoFocus
            className="border-0 shadow-none focus-visible:ring-0"
          />
        </div>
        <ul className="max-h-72 overflow-y-auto p-2">
          {filtered.length === 0 && (
            <li className="px-3 py-4 text-center text-sm text-muted-foreground">No matches.</li>
          )}
          {filtered.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                className="flex w-full items-center justify-between gap-2 rounded-md px-3 py-2 text-left text-sm hover:bg-accent"
                onClick={() => {
                  onOpenChange(false)
                  item.run()
                }}
              >
                <span className="font-medium">{item.label}</span>
                <span className="truncate text-xs text-muted-foreground">{item.hint}</span>
              </button>
            </li>
          ))}
        </ul>
      </DialogContent>
    </Dialog>
  )
}

export function ActivityDrawer({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const api = useApi()
  const { user } = useAuth()
  const { refresh } = useDay()
  const [items, setItems] = useState<ActivityItem[]>([])
  const [loadedAt, setLoadedAt] = useState<number>(0)
  const [reloadKey, setReloadKey] = useState<number>(0)
  const [busyId, setBusyId] = useState<string | null>(null)
  const loading = open && loadedAt !== reloadKey

  useEffect(() => {
    if (!open) return
    let stale = false
    api<ActivityItem[]>('/activity?limit=30')
      .then((data) => {
        if (!stale) setItems(data)
      })
      .catch((caught: unknown) => {
        if (!stale) toast.error(errorMessage(caught))
      })
      .finally(() => {
        if (!stale) setLoadedAt(reloadKey)
      })
    return () => {
      stale = true
    }
  }, [open, api, reloadKey])

  const load = useCallback(() => {
    setReloadKey((k) => k + 1)
  }, [])

  const undoItem = async (id: string) => {
    setBusyId(id)
    try {
      await api('/companion/undo', {
        method: 'POST',
        body: { request_id: crypto.randomUUID(), execution_ids: [id] },
      })
      refresh()
      load()
    } catch (caught) {
      toast.error(errorMessage(caught))
    } finally {
      setBusyId(null)
    }
  }

  const fmt = new Intl.DateTimeFormat(user?.locale ?? 'en-US', {
    timeZone: user?.timezone,
    hour: '2-digit',
    minute: '2-digit',
  })

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent>
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <History className="size-4" />
            Activity
          </SheetTitle>
          <SheetDescription>Recent changes you can undo anytime.</SheetDescription>
        </SheetHeader>
        <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-4">
          {loading && <p className="text-sm text-muted-foreground">{strings.loading}</p>}
          {!loading && items.length === 0 && (
            <p className="text-sm text-muted-foreground">No actions yet.</p>
          )}
          <ul className="flex flex-col divide-y">
            {items.map((item) => (
              <li key={item.execution_id} className="flex items-start justify-between gap-2 py-2.5">
                <div className="min-w-0 flex-1">
                  <p
                    className={
                      item.status === 'undone'
                        ? 'text-sm text-muted-foreground line-through'
                        : 'text-sm'
                    }
                  >
                    {item.summary}
                  </p>
                  <div className="mt-0.5 flex items-center gap-2 text-xs text-muted-foreground">
                    <span>{fmt.format(new Date(item.created_at))}</span>
                    <Badge variant="outline" className="text-[10px]">
                      {item.tool}
                    </Badge>
                    {item.status === 'undone' && <span>{strings.forms.undone}</span>}
                  </div>
                </div>
                {item.status === 'executed' && (
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={busyId === item.execution_id}
                    onClick={() => void undoItem(item.execution_id)}
                  >
                    <Undo2 className="size-3.5" />
                    Undo
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </div>
      </SheetContent>
    </Sheet>
  )
}
