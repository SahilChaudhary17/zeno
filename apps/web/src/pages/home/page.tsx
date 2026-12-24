import { strings } from '@/shared/lib/strings'

export default function Home() {
  return (
    <main className="mx-auto max-w-2xl p-8">
      <h1 className="text-3xl font-semibold">{strings.appName}</h1>
      <p className="text-neutral-600">{strings.tagline}</p>
    </main>
  )
}
