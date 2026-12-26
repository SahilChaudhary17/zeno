import { PiggyBank } from 'lucide-react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { Progress } from '@/shared/components/ui/progress'
import { useTool } from '@/shared/hooks/use-tool'
import { formatMoney, minorDigits } from '@/shared/lib/format'
import { toMinor } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import type { Jar, WalletPage } from '@/shared/types/planner'

interface JarsProps {
  data: WalletPage
  locale: string
}

const t = strings.wallet

export function Jars({ data, locale }: JarsProps) {
  const { run, pending } = useTool()
  const money = (minor: number) => formatMoney(minor, data.currency, locale)
  const unit = 10 ** minorDigits(data.currency)
  const steps = (jar: Jar) => [...new Set([25 * unit, 100 * unit, jar.monthly_minor ?? 0])]

  return (
    <SectionCard
      title={t.jars}
      icon={PiggyBank}
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.addJar}</Button>}
          title={t.addJar}
          fields={[
            { name: 'name', label: t.jarName, type: 'text', required: true, maxLength: 60 },
            { name: 'target', label: t.target, type: 'number', required: true, step: 0.01, min: 0 },
            { name: 'monthly', label: t.perMonth, type: 'number', step: 0.01, min: 0 },
          ]}
          build={(v) => ({
            tool: 'jar.create',
            args: {
              name: v.name,
              target_minor: toMinor(String(v.target), data.currency),
              monthly_minor: toMinor(String(v.monthly), data.currency) || null,
            },
          })}
        />
      }
    >
      {data.jars.length === 0 && <EmptyHint text={t.noJars} />}
      {data.jars.map((jar) => (
        <div key={jar.id} className="flex flex-col gap-2">
          <div className="flex items-center gap-2 text-sm">
            <span className="flex-1 font-medium">{jar.name}</span>
            <span className="text-muted-foreground">
              {t.saved(money(jar.saved_minor), money(jar.target_minor))}
            </span>
            <DeleteButton name={jar.name} tool="jar.delete" args={{ jar_ref: jar.id }} />
          </div>
          <Progress value={Math.min(100, (jar.saved_minor / jar.target_minor) * 100)} />
          <div className="flex flex-wrap gap-2">
            {steps(jar)
              .filter(Boolean)
              .map((amount) => (
                <Button
                  key={amount}
                  size="sm"
                  variant="outline"
                  disabled={pending}
                  onClick={() => void run('jar.deposit', { jar_ref: jar.id, amount_minor: amount })}
                >
                  {t.addAmount(money(amount))}
                </Button>
              ))}
          </div>
        </div>
      ))}
    </SectionCard>
  )
}
