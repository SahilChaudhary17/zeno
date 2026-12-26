import { RotateCw, Volume2 } from 'lucide-react'
import { useState } from 'react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import type { FlipCard } from '@/shared/types/planner'

interface FlipCardsProps {
  cards: FlipCard[]
  /** What a new card belongs to, e.g. `{ deck: 'study', subject_ref: 2 }`. */
  target: Record<string, unknown>
  /** BCP 47 language for reading the back aloud; no button when unset. */
  speak?: string
}

const t = strings.cards

/** Shows one card at a time, weakest first. */
export function FlipCards({ cards, target, speak }: FlipCardsProps) {
  const { run, pending } = useTool()
  const [index, setIndex] = useState(0)
  const [flipped, setFlipped] = useState(false)
  const card = cards.length ? cards[index % cards.length] : null

  const next = () => {
    setFlipped(false)
    setIndex((i) => i + 1)
  }
  const review = async (knew: boolean) => {
    if (card && (await run('card.review', { card_ref: card.id, knew }, true))) next()
  }

  return (
    <div className="flex flex-col gap-2">
      {card ? (
        <>
          <button
            type="button"
            onClick={() => setFlipped((f) => !f)}
            className="flex min-h-28 flex-col items-center justify-center gap-2 rounded-xl border bg-muted/50 p-4 text-center"
          >
            <span className="text-lg font-medium">{flipped ? card.back : card.front}</span>
            <span className="flex items-center gap-1 text-xs text-muted-foreground">
              <RotateCw className="size-3" />
              {flipped ? t.level(card.level) : t.flip}
            </span>
          </button>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={pending}
              onClick={() => void review(false)}
            >
              {t.again}
            </Button>
            <Button size="sm" disabled={pending} onClick={() => void review(true)}>
              {t.gotIt}
            </Button>
            <Button variant="ghost" size="sm" onClick={next}>
              {t.skip}
            </Button>
            {speak && (
              <Button
                variant="ghost"
                size="icon-sm"
                aria-label={t.speak}
                onClick={() => {
                  if (!('speechSynthesis' in window)) return
                  const said = new SpeechSynthesisUtterance(card.back)
                  said.lang = speak
                  window.speechSynthesis.speak(said)
                }}
              >
                <Volume2 />
              </Button>
            )}
            <span className="ml-auto" />
            <DeleteButton name={card.front} tool="card.delete" args={{ card_ref: card.id }} />
          </div>
        </>
      ) : (
        <EmptyHint text={t.empty} />
      )}
      <ToolFormDialog
        trigger={
          <Button variant="outline" size="sm" className="self-start">
            {t.add}
          </Button>
        }
        title={t.add}
        fields={[
          { name: 'front', label: t.front, type: 'text', required: true, maxLength: 200 },
          { name: 'back', label: t.back, type: 'text', required: true, maxLength: 300 },
        ]}
        build={(v) => ({ tool: 'card.add', args: { ...target, front: v.front, back: v.back } })}
      />
    </div>
  )
}
