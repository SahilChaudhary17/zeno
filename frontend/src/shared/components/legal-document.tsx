import { Link } from 'react-router'
import type { LegalText } from '@/shared/lib/legal'
import { strings } from '@/shared/lib/strings'

interface LegalDocumentProps {
  title: string
  text: LegalText
}

export function LegalDocument({ title, text }: LegalDocumentProps) {
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 p-8">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="text-sm text-muted-foreground">{strings.legal.updated(text.updated)}</p>
      <p>{text.intro}</p>
      {text.sections.map((section) => (
        <section key={section.heading} className="flex flex-col gap-2">
          <h2 className="text-lg font-semibold">{section.heading}</h2>
          <ul className="flex list-disc flex-col gap-1.5 pl-5 text-sm">
            {section.points.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
        </section>
      ))}
      {text.links?.map((link) => (
        <a key={link.href} href={link.href} target="_blank" rel="noreferrer" className="underline">
          {link.label}
        </a>
      ))}
      <Link to="/" className="underline underline-offset-4">
        {strings.legal.back}
      </Link>
    </main>
  )
}
