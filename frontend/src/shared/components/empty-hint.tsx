interface EmptyHintProps {
  text: string
}

export function EmptyHint({ text }: EmptyHintProps) {
  return <p className="text-sm text-muted-foreground">{text}</p>
}
