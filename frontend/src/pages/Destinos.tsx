import { useEffect, useMemo, useState } from 'react'
import {
  ArrowRight,
  Clock3,
  LayoutGrid,
  List,
  MapPin,
  Search,
} from 'lucide-react'
import { isRegionalRoute, displayCity, normalizeCity } from '../data/destinos'
import { travelApi } from '../services/api'
import { paginateRows } from '../utils/pagination'
import { Pagination } from '../components/Pagination'
import { RouteArt } from '../components/RouteArt'
import './destinos.css'

type Props = {
  onSelectRoute: (origin: string, destination: string) => void
}

type ViewMode = 'cards' | 'table'

type RouteCard = {
  origin: string
  destination: string
  km: number
  minutes: number
  /** Salidas por día; la API todavía no lo entrega, así que es opcional. */
  departuresPerDay?: number
}

const PAGE_SIZES = [10, 20, 50]

const formatDuration = (minutes: number) => {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (!hours) return `${rest} min`
  return rest ? `${hours} h ${rest} min` : `${hours} h`
}

const departuresLabel = (count: number) => `${count} ${count === 1 ? 'salida' : 'salidas'}/día`

export function Destinos({ onSelectRoute }: Props) {
  const [search, setSearch] = useState('')
  const [view, setView] = useState<ViewMode>('cards')
  const [routeItems, setRouteItems] = useState<RouteCard[]>([])
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(PAGE_SIZES[0])

  useEffect(() => {
    let active = true
    travelApi.routes()
      .then((items) => {
        if (!active) return
        setRouteItems(items.filter((route) => isRegionalRoute(route.origen, route.destino)).map((route) => ({
          origin: route.origen,
          destination: route.destino,
          km: route.distancia_km,
          minutes: route.duracion_estimada_min,
        })))
      })
      .catch(() => undefined)
    return () => { active = false }
  }, [])

  const filteredRoutes = useMemo(() => {
    const term = normalizeCity(search)
    if (!term) return routeItems

    return routeItems.filter((route) =>
      normalizeCity(route.origin).includes(term) ||
      normalizeCity(route.destination).includes(term)
    )
  }, [search, routeItems])

  const paged = paginateRows(filteredRoutes, page, pageSize)
  const first = paged.total === 0 ? 0 : (paged.page - 1) * pageSize + 1
  const last = first === 0 ? 0 : first + paged.rows.length - 1
  const showFrequency = paged.rows.some((route) => route.departuresPerDay !== undefined)

  const changeSearch = (value: string) => {
    setSearch(value)
    setPage(1)
  }

  const changePageSize = (value: number) => {
    setPageSize(value)
    setPage(1)
  }

  const footer = paged.total > 0 && (
    <div className={`destinations-footer destinations-footer--${view}`}>
      <div className="destinations-footer-info">
        <p className="destinations-summary" aria-live="polite">
          Mostrando {first} - {last} de {paged.total} rutas
        </p>
        <label className="destinations-size">
          Mostrar
          <select
            value={pageSize}
            onChange={(event) => changePageSize(Number(event.target.value))}
          >
            {PAGE_SIZES.map((size) => (
              <option key={size} value={size}>{size}</option>
            ))}
          </select>
          por página
        </label>
      </div>
      <Pagination page={paged.page} pages={paged.pages} onChange={setPage} label="Paginación de rutas" />
    </div>
  )

  return (
    <main className="wrap destinations-page">
      <header className="destinations-heading">
        <div className="destinations-heading-text">
          <p className="destinations-eyebrow">
            <MapPin size={15} aria-hidden="true" /> EXPLORA NORTE DE SANTANDER
          </p>
          <h1>Destinos y rutas</h1>
          <p className="destinations-lead">
            Explora las conexiones intermunicipales disponibles y encuentra tu próximo viaje
            por Norte de Santander.
          </p>
        </div>
        <div className="destinations-heading-art">
          <RouteArt />
        </div>
      </header>

      <section className="destinations-toolbar" aria-label="Buscar y cambiar vista">
        <label className="destinations-search">
          <Search size={19} aria-hidden="true" />
          <input
            type="search"
            value={search}
            onChange={(event) => changeSearch(event.target.value)}
            placeholder="Buscar ciudad de origen o destino…"
            aria-label="Buscar rutas por ciudad"
          />
        </label>
        <div className="destinations-view-toggle" role="group" aria-label="Tipo de visualización">
          <button
            type="button"
            className={view === 'cards' ? 'active' : ''}
            aria-pressed={view === 'cards'}
            onClick={() => setView('cards')}
          >
            <LayoutGrid size={17} aria-hidden="true" /> Tarjetas
          </button>
          <button
            type="button"
            className={view === 'table' ? 'active' : ''}
            aria-pressed={view === 'table'}
            onClick={() => setView('table')}
          >
            <List size={17} aria-hidden="true" /> Tabla
          </button>
        </div>
      </section>

      {filteredRoutes.length === 0 ? (
        <div className="destinations-empty">
          <Search size={26} aria-hidden="true" />
          <strong>No encontramos esa ruta</strong>
          <p>Prueba con otra ciudad o revisa la escritura.</p>
          <button type="button" onClick={() => changeSearch('')}>Limpiar búsqueda</button>
        </div>
      ) : view === 'cards' ? (
        <>
          <section className="destinations-grid" aria-label="Rutas disponibles">
            {paged.rows.map((route) => (
              <article className="destination-route-card" key={route.origin + route.destination}>
                <div className="destination-route-topline">
                  {route.departuresPerDay !== undefined ? (
                    <span className="destination-badge">
                      <i aria-hidden="true" /> {departuresLabel(route.departuresPerDay)}
                    </span>
                  ) : (
                    <span className="destination-badge destination-badge--plain">
                      <i aria-hidden="true" /> RUTA INTERMUNICIPAL
                    </span>
                  )}
                  <span className="destination-route-km">{route.km} km</span>
                </div>

                <div className="destination-route-cities">
                  <div>
                    <small>ORIGEN</small>
                    <strong>{displayCity(route.origin)}</strong>
                  </div>
                  <span className="destination-route-link" aria-hidden="true">
                    <i className="dot dot--start" />
                    <span className="dots" />
                    <span className="destination-route-arrow"><ArrowRight size={17} /></span>
                    <span className="dots" />
                    <i className="dot dot--end" />
                  </span>
                  <div className="destination-route-to">
                    <small>DESTINO</small>
                    <strong>{displayCity(route.destination)}</strong>
                  </div>
                </div>

                <div className="destination-route-footer">
                  <span><Clock3 size={17} aria-hidden="true" /> {formatDuration(route.minutes)}</span>
                  <button
                    type="button"
                    aria-label={`Buscar viaje de ${displayCity(route.origin)} a ${displayCity(route.destination)}`}
                    onClick={() => onSelectRoute(route.origin, route.destination)}
                  >
                    Buscar viaje <ArrowRight size={16} aria-hidden="true" />
                  </button>
                </div>
              </article>
            ))}
          </section>
          {footer}
        </>
      ) : (
        <div className="destinations-table-card">
          <div
            className="destinations-table-wrap"
            role="region"
            aria-label="Tabla de rutas"
            tabIndex={0}
          >
            <table className="destinations-table">
              <caption className="sr-only">Rutas intermunicipales disponibles</caption>
              <thead>
                <tr>
                  <th scope="col">Ruta intermunicipal</th>
                  {showFrequency && <th scope="col">Frecuencia</th>}
                  <th scope="col">Distancia</th>
                  <th scope="col">Duración est.</th>
                  <th scope="col" className="destination-table-action">Acción</th>
                </tr>
              </thead>
              <tbody>
                {paged.rows.map((route) => (
                  <tr key={route.origin + route.destination}>
                    <td>
                      <span className="destination-city">
                        <i className="destination-dot" aria-hidden="true" />
                        <strong>{displayCity(route.origin)}</strong>
                        <span className="destination-chip" aria-hidden="true"><ArrowRight size={15} /></span>
                        <span className="sr-only"> a </span>
                        <strong>{displayCity(route.destination)}</strong>
                      </span>
                    </td>
                    {showFrequency && (
                      <td>
                        {route.departuresPerDay !== undefined && (
                          <span className="destination-pill">{departuresLabel(route.departuresPerDay)}</span>
                        )}
                      </td>
                    )}
                    <td>{route.km} km</td>
                    <td>{formatDuration(route.minutes)}</td>
                    <td className="destination-table-action">
                      <button
                        type="button"
                        aria-label={`Buscar viaje de ${displayCity(route.origin)} a ${displayCity(route.destination)}`}
                        onClick={() => onSelectRoute(route.origin, route.destination)}
                      >
                        Buscar viaje <ArrowRight size={16} aria-hidden="true" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {footer}
        </div>
      )}
    </main>
  )
}