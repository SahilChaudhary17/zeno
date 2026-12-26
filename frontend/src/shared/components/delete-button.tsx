import { X } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'

interface DeleteButtonProps {
  name: string
  tool: string
  args: Record<string, unknown>
}

/** Deletes are soft, and the toast offers Undo, so no confirmation step. */
export function DeleteButton({ name, tool, args }: DeleteButtonProps) {
  const { run, pending } = useTool()
  return (
    <Button
      variant="ghost"
      size="icon-sm"
      disabled={pending}
      aria-label={strings.remove(name)}
      onClick={() => void run(tool, args)}
    >
      <X />
    </Button>
  )
}
