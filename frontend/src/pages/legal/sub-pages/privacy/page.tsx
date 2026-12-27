import { LegalDocument } from '@/shared/components/legal-document'
import { privacy } from '@/shared/lib/legal'
import { strings } from '@/shared/lib/strings'

export default function Privacy() {
  return <LegalDocument title={strings.legal.privacy} text={privacy} />
}
