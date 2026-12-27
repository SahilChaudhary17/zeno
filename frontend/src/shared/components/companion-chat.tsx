import {
  AlertCircle,
  BookOpen,
  CalendarDays,
  Check,
  Droplet,
  HeartPulse,
  House,
  ListTodo,
  NotebookPen,
  Sparkles,
  Undo2,
  Wallet,
  type LucideIcon,
} from 'lucide-react'
import { Bubble, BubbleContent } from '@/shared/components/ui/bubble'
import { Button } from '@/shared/components/ui/button'
import { Item, ItemContent, ItemGroup, ItemMedia, ItemTitle } from '@/shared/components/ui/item'
import { Marker, MarkerContent, MarkerIcon } from '@/shared/components/ui/marker'
import { Message, MessageContent } from '@/shared/components/ui/message'
import {
  MessageScroller,
  MessageScrollerButton,
  MessageScrollerContent,
  MessageScrollerItem,
  MessageScrollerProvider,
  MessageScrollerViewport,
} from '@/shared/components/ui/message-scroller'
import type { Turn } from '@/shared/hooks/use-companion'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { CompanionResponse } from '@/shared/types/api'

const t = strings.companion

// The first part of a tool's name says what kind of thing changed.
const ICONS: [LucideIcon, string[]][] = [
  [Wallet, ['expense', 'bill', 'jar', 'trip']],
  [Droplet, ['water']],
  [HeartPulse, ['steps', 'sleep', 'food', 'workout', 'mood', 'yoga', 'practice', 'athlete']],
  [CalendarDays, ['block', 'event', 'reminder', 'day', 'stop']],
  [ListTodo, ['task', 'habit', 'focus', 'goal', 'milestone']],
  [NotebookPen, ['note', 'gratitude', 'journal', 'review']],
  [BookOpen, ['book', 'reading', 'card', 'subject']],
  [House, ['list', 'meal', 'chore', 'plant', 'person']],
]

function iconFor(tool: string): LucideIcon {
  const prefix = tool.split('.')[0]
  return ICONS.find(([, prefixes]) => prefixes.includes(prefix))?.[0] ?? Sparkles
}

function Said({ text }: { text: string }) {
  return (
    <Message align="end">
      <MessageContent>
        <Bubble align="end" variant="default">
          <BubbleContent>
            <span className="sr-only">{t.youSaid}: </span>
            {text}
          </BubbleContent>
        </Bubble>
      </MessageContent>
    </Message>
  )
}

function Reply({ text }: { text: string }) {
  return (
    <Message>
      <MessageContent>
        <Bubble variant="muted">
          <BubbleContent>{text}</BubbleContent>
        </Bubble>
      </MessageContent>
    </Message>
  )
}

/** One plain row for each thing that was done, or could not be. */
function Changes({ response, undone }: { response: CompanionResponse; undone: boolean }) {
  return (
    <ItemGroup className="gap-1.5">
      {response.executed.map((item) => {
        const Icon = iconFor(item.tool)
        return (
          <Item key={item.execution_id} variant="outline" size="sm" className="bg-card">
            <ItemMedia>
              <Icon className="size-4 text-primary-ink" aria-hidden="true" />
            </ItemMedia>
            <ItemContent>
              <ItemTitle className={cn(undone && 'text-muted-foreground line-through')}>
                {item.summary}
              </ItemTitle>
            </ItemContent>
            {!undone && <Check className="size-4 text-success" aria-hidden="true" />}
          </Item>
        )
      })}
      {response.rejected.map((item, index) => (
        <Item key={index} variant="outline" size="sm" className="border-destructive/40 bg-card">
          <ItemMedia>
            <AlertCircle className="size-4 text-destructive" aria-hidden="true" />
          </ItemMedia>
          <ItemContent>
            <ItemTitle className="text-destructive">{item.reason}</ItemTitle>
          </ItemContent>
        </Item>
      ))}
    </ItemGroup>
  )
}

/** The line under a change: it was saved, and can be taken back. */
function Checkpoint({
  count,
  undone,
  disabled,
  onUndo,
}: {
  count: number
  undone: boolean
  disabled: boolean
  onUndo: () => void
}) {
  return (
    <Marker variant="separator" className="text-xs">
      <MarkerContent className="inline-flex items-center gap-2">
        {undone ? (
          t.undone
        ) : (
          <>
            {t.saved(count)}
            <Button variant="outline" size="sm" disabled={disabled} onClick={onUndo}>
              <Undo2 />
              {t.undo}
            </Button>
          </>
        )}
      </MarkerContent>
    </Marker>
  )
}

function Welcome({ onPick }: { onPick: (text: string) => void }) {
  return (
    <div className="my-auto flex flex-col items-center gap-3 text-center">
      <span className="flex size-12 items-center justify-center rounded-full bg-secondary">
        <Sparkles className="size-6 text-primary-ink" aria-hidden="true" />
      </span>
      <div>
        <p className="text-base font-semibold">{t.welcome}</p>
        <p className="text-sm text-muted-foreground">{t.welcomeHint}</p>
      </div>
      <div className="flex flex-col items-stretch gap-2">
        {t.suggestions.map((suggestion) => (
          <Button
            key={suggestion}
            variant="outline"
            size="sm"
            className="h-auto rounded-full py-1.5 whitespace-normal"
            onClick={() => onPick(suggestion)}
          >
            {suggestion}
          </Button>
        ))}
      </div>
    </div>
  )
}

export function CompanionChat({
  thread,
  pending,
  busy,
  transcribing,
  listening,
  error,
  onPick,
  onUndo,
}: {
  thread: Turn[]
  pending: string | null
  busy: boolean
  transcribing: boolean
  listening: string | null
  error: string | null
  onPick: (text: string) => void
  onUndo: (batchId: string) => void
}) {
  const empty = !thread.length && !busy && !pending && !error
  return (
    <MessageScrollerProvider autoScroll defaultScrollPosition="end">
      <MessageScroller className="mb-3 min-h-0 flex-1">
        <MessageScrollerViewport aria-label={t.title}>
          <MessageScrollerContent className="gap-4 pr-1">
            {empty && <Welcome onPick={onPick} />}
            {thread.map(({ response, undone }) => (
              <MessageScrollerItem
                key={response.request_id}
                messageId={response.request_id}
                className="space-y-2"
              >
                {response.transcript && <Said text={response.transcript} />}
                {response.executed.length ? (
                  <Changes response={response} undone={undone} />
                ) : (
                  <Reply text={response.reply_text} />
                )}
                {response.executed.length > 0 && response.follow_up && (
                  <Reply text={response.follow_up} />
                )}
                {response.batch_id && (
                  <Checkpoint
                    count={response.executed.length}
                    undone={undone}
                    disabled={busy}
                    onUndo={() => onUndo(response.batch_id as string)}
                  />
                )}
              </MessageScrollerItem>
            ))}
            {pending && (
              <MessageScrollerItem messageId="pending">
                <Said text={pending} />
              </MessageScrollerItem>
            )}
            {(busy || listening || error) && (
              <MessageScrollerItem messageId="status">
                <Marker role="status" className={cn(error && !busy && 'text-destructive')}>
                  <MarkerIcon>
                    {error && !busy ? (
                      <AlertCircle />
                    ) : (
                      <Sparkles className="text-primary-ink motion-safe:animate-pulse" />
                    )}
                  </MarkerIcon>
                  <MarkerContent>
                    {transcribing ? t.transcribing : busy ? t.thinking : (listening ?? error)}
                  </MarkerContent>
                </Marker>
              </MessageScrollerItem>
            )}
          </MessageScrollerContent>
        </MessageScrollerViewport>
        <MessageScrollerButton />
      </MessageScroller>
    </MessageScrollerProvider>
  )
}
