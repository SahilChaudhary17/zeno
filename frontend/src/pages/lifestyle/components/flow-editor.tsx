import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/components/ui/dialog'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'

interface FlowEditorProps {
  flow: string[]
}

const t = strings.yoga
const PRESETS: Record<string, string[]> = {
  wake: ['mountain', 'cat_cow', 'down_dog', 'low_lunge', 'warrior', 'mountain'],
  strong: ['down_dog', 'low_lunge', 'warrior', 'triangle', 'bridge', 'down_dog'],
  unwind: ['cat_cow', 'low_lunge', 'bridge', 'child'],
}

export function FlowEditor({ flow }: FlowEditorProps) {
  const { run, pending } = useTool()
  const [open, setOpen] = useState(false)
  const [poses, setPoses] = useState(flow)

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        setPoses(flow)
        setOpen(next)
      }}
    >
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          {t.edit}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t.edit}</DialogTitle>
          <DialogDescription>{t.tapOrder}</DialogDescription>
        </DialogHeader>
        <div className="flex flex-wrap gap-2" role="group" aria-label={t.presets}>
          {Object.entries(PRESETS).map(([key, preset]) => (
            <Button key={key} size="sm" variant="secondary" onClick={() => setPoses(preset)}>
              {t.presetNames[key]}
            </Button>
          ))}
          <Button size="sm" variant="ghost" onClick={() => setPoses([])}>
            {t.clear}
          </Button>
        </div>
        <div className="grid grid-cols-2 gap-2">
          {Object.entries(t.poses).map(([key, label]) => (
            <Button
              key={key}
              variant="outline"
              disabled={poses.length >= 16}
              onClick={() => setPoses([...poses, key])}
            >
              {label}
            </Button>
          ))}
        </div>
        <p className="text-sm">{poses.map((p) => t.poses[p]).join(' → ')}</p>
        <Button
          disabled={pending || !poses.length}
          onClick={async () => {
            if (await run('yoga.set_flow', { poses })) setOpen(false)
          }}
        >
          {t.saveFlow}
        </Button>
      </DialogContent>
    </Dialog>
  )
}
