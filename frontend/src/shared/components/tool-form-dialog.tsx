import { useState, type FormEvent, type ReactNode } from 'react'
import { Button } from '@/shared/components/ui/button'
import { Checkbox } from '@/shared/components/ui/checkbox'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/components/ui/dialog'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { NativeSelect } from '@/shared/components/ui/native-select'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import { WEEKDAYS } from '@/shared/lib/weekdays'

export type FieldValue = string | boolean

export interface FormField {
  name: string
  label: string
  /** `weekdays`: a comma-separated list of `mon`…`sun`, in week order. */
  type: 'text' | 'number' | 'date' | 'time' | 'select' | 'checkbox' | 'weekdays'
  options?: { value: string; label: string }[]
  initial?: FieldValue
  required?: boolean
  min?: number
  max?: number
  step?: number
  maxLength?: number
  hint?: string | ((values: FormValues) => string)
  /** Shown only while this holds for the current values. */
  showIf?: (values: FormValues) => boolean
}

export type FormValues = Record<string, FieldValue>

interface ToolFormDialogProps {
  trigger: ReactNode
  title: string
  description?: string
  submitLabel?: string
  fields: FormField[]
  /** Turns the form into a tool call. Return null to cancel (nothing is sent). */
  build: (values: FormValues) => { tool: string; args: Record<string, unknown> } | null
}

function initialValues(fields: FormField[]): FormValues {
  return Object.fromEntries(
    fields.map((f) => [f.name, f.initial ?? (f.type === 'checkbox' ? false : '')]),
  )
}

/** A small form that ends in one executor call. The backend does all validation. */
export function ToolFormDialog({
  trigger,
  title,
  description,
  submitLabel,
  fields,
  build,
}: ToolFormDialogProps) {
  const { run, pending } = useTool()
  const [open, setOpen] = useState(false)
  const [values, setValues] = useState<FormValues>(() => initialValues(fields))

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    const call = build(values)
    if (!call) return
    if (await run(call.tool, call.args)) setOpen(false)
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (next) setValues(initialValues(fields))
        setOpen(next)
      }}
    >
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription className={description ? undefined : 'sr-only'}>
            {description ?? title}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="flex flex-col gap-4">
          {fields.map((field) => {
            if (field.showIf && !field.showIf(values)) return null
            const id = `field-${field.name}`
            const set = (value: FieldValue) => setValues((v) => ({ ...v, [field.name]: value }))
            if (field.type === 'weekdays') {
              const chosen = String(values[field.name]).split(',').filter(Boolean)
              return (
                <div key={field.name} className="flex flex-col gap-2">
                  <span id={id} className="text-sm leading-none font-medium">
                    {field.label}
                  </span>
                  <ToggleGroup
                    type="multiple"
                    variant="outline"
                    role="group"
                    aria-labelledby={id}
                    className="w-full"
                    value={chosen}
                    onValueChange={(days) =>
                      set(WEEKDAYS.filter((d) => days.includes(d)).join(','))
                    }
                  >
                    {WEEKDAYS.map((d) => (
                      <ToggleGroupItem
                        key={d}
                        value={d}
                        aria-label={strings.weekdays.long[d]}
                        className="flex-1"
                      >
                        {strings.weekdays.short[d]}
                      </ToggleGroupItem>
                    ))}
                  </ToggleGroup>
                  {field.hint && (
                    <p className="text-xs text-muted-foreground">
                      {typeof field.hint === 'function' ? field.hint(values) : field.hint}
                    </p>
                  )}
                </div>
              )
            }
            if (field.type === 'checkbox') {
              return (
                <div key={field.name} className="flex items-center gap-2">
                  <Checkbox
                    id={id}
                    checked={values[field.name] === true}
                    onCheckedChange={(checked) => set(checked === true)}
                  />
                  <Label htmlFor={id}>{field.label}</Label>
                </div>
              )
            }
            return (
              <div key={field.name} className="flex flex-col gap-2">
                <Label htmlFor={id}>{field.label}</Label>
                {field.type === 'select' ? (
                  <NativeSelect
                    id={id}
                    className="w-full"
                    value={String(values[field.name])}
                    onChange={(e) => set(e.target.value)}
                  >
                    {field.options?.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </NativeSelect>
                ) : (
                  <Input
                    id={id}
                    type={field.type}
                    value={String(values[field.name])}
                    required={field.required}
                    min={field.min}
                    max={field.max}
                    step={field.step}
                    maxLength={field.maxLength}
                    inputMode={field.type === 'number' ? 'decimal' : undefined}
                    onChange={(e) => set(e.target.value)}
                  />
                )}
              </div>
            )
          })}
          <DialogFooter>
            <Button type="submit" disabled={pending}>
              {submitLabel ?? strings.save}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
