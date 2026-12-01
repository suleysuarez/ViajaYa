export const money = (value: number) =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    maximumFractionDigits: 0,
  }).format(value)
export const clock = (time: number) =>
  new Intl.DateTimeFormat('es-CO', {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
    timeZone: 'America/Bogota',
  }).format(time)
export const dateLabel = (time: number) =>
  new Intl.DateTimeFormat('es-CO', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'America/Bogota',
  }).format(time)
export const day = (time = Date.now()) =>
  new Date(time - 5 * 3600000).toISOString().slice(0, 10)
export const total = (rows: { price: number }[]) =>
  rows.reduce((sum, row) => sum + row.price, 0)
export const duration = (start: number, end: number) => {
  const minutes = Math.round((end - start) / 60000)
  return (
    Math.floor(minutes / 60) +
    ' h ' +
    (minutes % 60 ? (minutes % 60) + ' min' : '')
  )
}
export const go = (page: string) => {
  window.location.hash = page
}
/** Las fechas del backend vienen en hora local de Colombia (UTC-5, sin zona en el texto). */
export const colombiaTime = (value: string) => Date.parse(value + '-05:00')
