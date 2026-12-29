/** Keeps every screen on the palette in `index.css`. */
const sources = import.meta.glob<string>('/src/**/*.{ts,tsx}', {
  query: '?raw',
  import: 'default',
  eager: true,
})

const RAW_CLASS =
  /\b(bg|text|border|fill|stroke|from|via|to|ring|outline|shadow|decoration|caret|accent|divide)-(white|black|(slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d+)/
const RAW_VALUE = /#[0-9a-fA-F]{6}\b|\b(rgba?|hsla?|oklch)\(|(fill|stroke|color)="(white|black)"/

test('no screen uses a colour outside the design tokens', () => {
  const offenders = Object.entries(sources)
    // chart.tsx only names recharts' default colours in selectors, to replace them.
    // google-mark.tsx is Google's "G", which its branding rules require in its own colours.
    .filter(
      ([path]) =>
        !path.includes('.test.') &&
        !path.endsWith('/ui/chart.tsx') &&
        !path.endsWith('/google/google-mark.tsx'),
    )
    .flatMap(([path, source]) =>
      source
        .split('\n')
        .filter((line) => RAW_CLASS.test(line) || RAW_VALUE.test(line))
        .map((line) => `${path}: ${line.trim()}`),
    )
  expect(Object.keys(sources).length).toBeGreaterThan(50)
  expect(offenders).toEqual([])
})
