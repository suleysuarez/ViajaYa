type CsvValue = string | number | null | undefined

function escapeCell(value: CsvValue): string {
  let text = String(value ?? '')

  if (typeof value === 'string' && /^[\s]*[=+\-@]/.test(text)) {
    text = "'" + text
  }

  return '"' + text.replace(/"/g, '""') + '"'
}

export function createCsv(
  headers: string[],
  rows: CsvValue[][],
): string {
  return '\uFEFF' + [headers, ...rows]
    .map(row => row.map(escapeCell).join(';'))
    .join('\r\n')
}

export function downloadCsv(
  filename: string,
  headers: string[],
  rows: CsvValue[][],
): void {
  const csv = createCsv(headers, rows)
  const blob = new Blob([csv], {
    type: 'text/csv;charset=utf-8;',
  })

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = filename.endsWith('.csv')
    ? filename
    : filename + '.csv'

  document.body.appendChild(link)
  link.click()
  link.remove()

  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
