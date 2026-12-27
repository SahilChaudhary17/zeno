interface BarsProps {
  label: string
  items: { key: string; label: string; value: number; text: string }[]
}

/** A small column chart. Each column states its value for screen readers and on hover. */
export function Bars({ label, items }: BarsProps) {
  const top = Math.max(1, ...items.map((i) => i.value))
  return (
    <ul aria-label={label} className="flex h-28 items-end gap-1">
      {items.map((item) => (
        <li
          key={item.key}
          title={`${item.label}: ${item.text}`}
          className="flex h-full min-w-0 flex-1 flex-col justify-end gap-1 text-center"
        >
          <span className="sr-only">{`${item.label}: ${item.text}`}</span>
          <span
            aria-hidden="true"
            className="rounded-t-sm bg-primary-ink/85"
            style={{ height: `${Math.max(2, (item.value / top) * 80)}%` }}
          />
          <span aria-hidden="true" className="truncate text-[10px] text-muted-foreground">
            {item.label}
          </span>
        </li>
      ))}
    </ul>
  )
}
