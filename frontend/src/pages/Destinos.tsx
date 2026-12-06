import { useEffect, useMemo, useState } from 'react'
import {
  ArrowRight,
  Clock3,
  LayoutGrid,
  List,
  MapPin,
  Route as RouteIcon,
  Search,
} from 'lucide-react'
import { isRegionalRoute, displayCity, normalizeCity } from '../data/destinos'
import { travelApi } from '../services/api'
import { cloudinaryUrl } from '../utils/cloudinary'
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
  imageUrl?: string
}

const formatDuration = (minutes: number) => {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return rest ? `${hours} h ${rest} min` : `${hours} h`
}

export function Destinos({ onSelectRoute }: Props) {
  const [search, setSearch] = useState('')
  const [view, setView] = useState<ViewMode>('cards')
  const [routeItems, setRouteItems] = useState<RouteCard[]>([])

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
          imageUrl: route.imagen_url ?? undefined,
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

  return (
    <main className="wrap destinations-page">
      <header className="destinations-heading">
        <p className="eyebrow"><MapPin size={15} /> EXPLORA NORTE DE SANTANDER</p>
        <div className="destinations-heading-row">
          <div>
            <h1>Destinos y rutas</h1>
            <p>Explora las conexiones disponibles y encuentra tu próximo viaje por Norte de Santander.</p>
          </div>
          <span className="destinations-count">{filteredRoutes.length} de {routeItems.length} rutas</span>
        </div>
      </header>

      <section className="destinations-toolbar" aria-label="Buscar y cambiar vista">
        <label className="destinations-search">
          <Search size={18} aria-hidden="true" />
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Buscar por ciudad de origen o destino"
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
            <LayoutGrid size={17} /> Tarjetas
          </button>
          <button
            type="button"
            className={view === 'table' ? 'active' : ''}
            aria-pressed={view === 'table'}
            onClick={() => setView('table')}
          >
            <List size={17} /> Tabla
          </button>
        </div>
      </section>

      {filteredRoutes.length === 0 ? (
        <div className="destinations-empty">
          <Search size={26} />
          <strong>No encontramos esa ruta</strong>
          <p>Prueba con otra ciudad o revisa la escritura.</p>
          <button type="button" onClick={() => setSearch('')}>Limpiar búsqueda</button>
        </div>
      ) : view === 'cards' ? (
        <section className="destinations-grid" aria-label="Rutas disponibles">
          {filteredRoutes.map((route) => (
            <article className="destination-route-card" key={route.origin + route.destination}>
              <div className="destination-route-photo">
                {route.imageUrl ? (
                  <img
                    src={cloudinaryUrl(route.imageUrl, { ancho: 640 })}
                    alt={`Paisaje del destino ${displayCity(route.destination)}`}
                    loading="lazy"
                    onError={(event) => { event.currentTarget.hidden = true }}
                  />
                ) : (
                  <div className="destination-route-photo-placeholder" aria-hidden="true" />
                )}
              </div>
              <div className="destination-route-topline">
                <span><RouteIcon size={14} /> CONEXIÓN INTERMUNICIPAL</span>
                <span>{route.km} km</span>
              </div>
              <div className="destination-route-cities">
                <div>
                  <small>ORIGEN</small>
                  <strong>{displayCity(route.origin)}</strong>
                </div>
                <span className="destination-route-arrow" aria-hidden="true"><ArrowRight size={18} /></span>
                <div>
                  <small>DESTINO</small>
                  <strong>{displayCity(route.destination)}</strong>
                </div>
              </div>
              <div className="destination-route-footer">
                <span><Clock3 size={15} /> {formatDuration(route.minutes)}</span>
                <button type="button" onClick={() => onSelectRoute(route.origin, route.destination)}>
                  Buscar viaje <ArrowRight size={15} />
                </button>
              </div>
            </article>
          ))}
        </section>
      ) : (
        <div className="destinations-table-wrap">
          <table className="destinations-table">
            <thead>
              <tr>
                <th scope="col">Origen</th>
                <th scope="col">Destino</th>
                <th scope="col">Distancia</th>
                <th scope="col">Duración estimada</th>
                <th scope="col"><span className="sr-only">Acción</span></th>
              </tr>
            </thead>
            <tbody>
              {filteredRoutes.map((route) => (
                <tr key={route.origin + route.destination}>
                  <td><span className="destination-city"><MapPin size={15} />{displayCity(route.origin)}</span></td>
                  <td><strong>{displayCity(route.destination)}</strong></td>
                  <td>{route.km} km</td>
                  <td>{formatDuration(route.minutes)}</td>
                  <td className="destination-table-action">
                    <button type="button" onClick={() => onSelectRoute(route.origin, route.destination)}>
                      Buscar viaje <ArrowRight size={15} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  )
}
