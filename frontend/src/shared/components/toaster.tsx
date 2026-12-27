/* eslint-disable react-refresh/only-export-components -- the one bridge to Sonner (§14.4) */
import { toast as sonner } from 'sonner'
import { Toaster as Sonner } from '@/shared/components/ui/sonner'
import { strings } from '@/shared/lib/strings'

export function Toaster() {
  return <Sonner position="top-center" />
}

export const toast = {
  /** Only ever for what the backend reports as executed. */
  applied(count: number, onUndo: () => void) {
    sonner.success(strings.companion.applied(count), {
      action: { label: strings.companion.undo, onClick: onUndo },
      duration: 8000,
    })
  },
}
