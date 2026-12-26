import { strings } from '@/shared/lib/strings'

interface ComingSoonProps {
  title: string
}

export function ComingSoon({ title }: ComingSoonProps) {
  return (
    <main className="flex flex-col gap-2 p-6 md:p-10">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="text-muted-foreground">{strings.nav.comingSoon}</p>
    </main>
  )
}
