import { Link } from 'react-router'
import { strings } from '@/shared/lib/strings'

interface LegalPlaceholderProps {
  title: string
}

/** TODO(owner): replace with reviewed legal text before public launch (AGENTS.md G9). */
export function LegalPlaceholder({ title }: LegalPlaceholderProps) {
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 p-8">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="text-muted-foreground">{strings.legal.placeholder}</p>
      <Link to="/" className="underline underline-offset-4">
        {strings.legal.back}
      </Link>
    </main>
  )
}
