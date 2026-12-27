import { LegalDocument } from '@/shared/components/legal-document'
import { terms } from '@/shared/lib/legal'
import { strings } from '@/shared/lib/strings'

export default function Terms() {
  return <LegalDocument title={strings.legal.terms} text={terms} />
}
