/**
 * Números que se dibujan en la botonera de paginación.
 *
 * Con pocas páginas se muestran todas; con muchas se conservan la primera, la
 * última y las vecinas de la actual, y el resto se resume con puntos suspensivos:
 *   1 … 4 [5] 6 … 12
 */
export type PageItem = number | 'ellipsis-start' | 'ellipsis-end'

export function pageItems(current: number, pages: number, siblings = 1): PageItem[] {
  const totalSlots = siblings * 2 + 5
  if (pages <= totalSlots) return Array.from({ length: pages }, (_, i) => i + 1)

  const left = Math.max(current - siblings, 2)
  const right = Math.min(current + siblings, pages - 1)
  const showStartDots = left > 3
  const showEndDots = right < pages - 2
  const range = (from: number, to: number) =>
    Array.from({ length: to - from + 1 }, (_, i) => from + i)

  if (!showStartDots) return [...range(1, 3 + siblings * 2), 'ellipsis-end', pages]
  if (!showEndDots) return [1, 'ellipsis-start', ...range(pages - (2 + siblings * 2), pages)]
  return [1, 'ellipsis-start', ...range(left, right), 'ellipsis-end', pages]
}