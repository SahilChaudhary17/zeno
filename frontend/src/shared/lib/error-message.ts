import { strings } from '@/shared/lib/strings'

export function errorMessage(error: unknown): string {
  const code = (error as { code?: string } | null)?.code
  return (code && strings.errors.byCode[code]) || strings.errors.generic
}
