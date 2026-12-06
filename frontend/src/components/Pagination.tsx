import { ChevronLeft, ChevronRight } from 'lucide-react'
import { pageItems } from '../utils/pageItems'
import './pagination.css'

type Props = {
  /** Página actual (empieza en 1). */
  page: number
  /** Total de páginas. */
  pages: number
  onChange: (page: number) => void
  /** Nombre accesible de la navegación (hay que diferenciarlo si hay varias). */
  label?: string
}

/**
 * Botonera numerada: ‹ 1 2 3 … 9 ›. La página actual se marca con
 * `aria-current="page"` y las flechas se desactivan en los extremos.
 */
export function Pagination({ page, pages, onChange, label = 'Paginación' }: Props) {
  const go = (target: number) => {
    if (target >= 1 && target <= pages && target !== page) onChange(target)
  }

  return (
    <nav className="pager" aria-label={label}>
      <ol className="pager__list">
        <li>
          <button
            type="button"
            className="pager__arrow"
            aria-label="Página anterior"
            disabled={page <= 1}
            onClick={() => go(page - 1)}
          >
            <ChevronLeft size={18} aria-hidden="true" />
          </button>
        </li>

        {pageItems(page, pages).map((item) =>
          typeof item === 'number' ? (
            <li key={item}>
              <button
                type="button"
                className={item === page ? 'pager__page pager__page--current' : 'pager__page'}
                aria-label={`Página ${item}`}
                aria-current={item === page ? 'page' : undefined}
                onClick={() => go(item)}
              >
                {item}
              </button>
            </li>
          ) : (
            <li key={item} className="pager__dots" aria-hidden="true">…</li>
          ),
        )}

        <li>
          <button
            type="button"
            className="pager__arrow"
            aria-label="Página siguiente"
            disabled={page >= pages}
            onClick={() => go(page + 1)}
          >
            <ChevronRight size={18} aria-hidden="true" />
          </button>
        </li>
      </ol>
    </nav>
  )
}