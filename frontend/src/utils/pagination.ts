/** Registros por página en todas las listas del proyecto. */
export const PAGE_SIZE = 20

/** Número de páginas (mínimo 1, incluso sin registros). */
export const totalPages = (total: number, size: number) =>
  Math.max(1, Math.ceil(Math.max(0, total) / Math.max(1, size)))

/** Ajusta la página pedida al rango válido [1, última]. */
export function clampPage(page: number, total: number, size: number) {
  return Math.min(Math.max(1, Math.floor(page) || 1), totalPages(total, size))
}

/** Filas de una página de una lista ya filtrada en el cliente. */
export function paginateRows<T>(rows: T[], page: number, size: number) {
  const current = clampPage(page, rows.length, size)
  const start = (current - 1) * size

  return {
    rows: rows.slice(start, start + size),
    page: current,
    pages: totalPages(rows.length, size),
    total: rows.length,
  }
}

/**
 * Para páginas pedidas al servidor: si llegó vacía y hay páginas anteriores
 * (por ejemplo, tras borrar el último registro de la página) devuelve la página
 * a la que hay que volver; si no hace falta, devuelve null.
 */
export function previousPageIfEmpty(page: number, received: number): number | null {
  return received === 0 && page > 1 ? page - 1 : null
}