import { Plus } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'

interface QuickAddProps {
  label: string
  tool: string
  args: (text: string) => Record<string, unknown>
  maxLength?: number
}

/** One line, one tool call. */
export function QuickAdd({ label, tool, args, maxLength = 120 }: QuickAddProps) {
  const { run, pending } = useTool()
  const [text, setText] = useState('')

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (text.trim() && (await run(tool, args(text.trim())))) setText('')
  }

  return (
    <form onSubmit={submit} className="flex gap-2">
      <Input
        aria-label={label}
        placeholder={label}
        maxLength={maxLength}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <Button type="submit" size="icon" disabled={pending || !text.trim()} aria-label={strings.add}>
        <Plus />
      </Button>
    </form>
  )
}
