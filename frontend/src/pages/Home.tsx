import { useState, type FormEvent } from 'react'
import {
  ArrowDownUp,
  ArrowRight,
  ArrowUpRight,
  BusFront,
  CalendarDays,
  Clock3,
  Compass,
  MapPin,
  Search as SearchIcon,
  ShieldCheck,
  Ticket,
} from 'lucide-react'
import type { Trip, Search, Purchase } from '../types/travel'
import { routes, seatsFor } from '../data/demo'
import { clock, day, duration, money } from '../utils/format'
import { travelApi } from '../services/api'
import { Empty, Notice } from '../components/UI'
type Props = {
  demo: boolean
  trips: Trip[]
  orders: Purchase[]
  choose: (t: Trip) => void
}
export function Home({ demo, trips, orders, choose }: Props) {
  const [allRoutes, setAllRoutes] = useState(false)
  const [query, setQuery] = useState<Search>({
    origin: '',
    destination: '',
    date: day(),
  })
  const [result, setResult] = useState<Trip[] | null>(null),
    [error, setError] = useState(''),
    [loading, setLoading] = useState(false)
  function change(next: Search) {
    setQuery(next)
    setResult(null)
    setError('')
  }
  async function search(e: FormEvent) {
    e.preventDefault()
    setError('')
    setResult(null)
    if (
      query.origin.trim().toLocaleLowerCase() ===
      query.destination.trim().toLocaleLowerCase()
    ) {
      setError('Elige dos ciudades diferentes.')
      return
    }
    setLoading(true)
    try {
      const normalize = (s: string) =>
        s
          .trim()
          .normalize('NFD')
          .replace(/[\u0300-\u036f]/g, '')
          .toLowerCase()
      setResult(
        demo
          ? trips.filter(
              (t) =>
                !t.cancelled &&
                t.departure > Date.now() &&
                day(t.departure) === query.date &&
                normalize(t.origin) === normalize(query.origin) &&
                normalize(t.destination) === normalize(query.destination),
            )
          : await travelApi.search(query),
      )
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }
  return (
    <main className="wrap">
      <section className="hero">
        <div>
          <p className="eyebrow">
            <span /> Transporte intermunicipal
          </p>
          <h1>
            Tu próximo viaje
            <br />
            <em>empieza aquí.</em>
          </h1>
          <p>
            Consulta rutas y horarios de bus y elige cómo viajar por Colombia.
          </p>
        </div>
        <aside
          className="route-art"
          aria-label="Ruta ilustrativa de Pamplona a Cúcuta"
        >
          <div className="ticket-top">
            <span>
              <BusFront size={18} /> ViajaYa
            </span>
            <span>Ruta ilustrativa</span>
          </div>
          <div className="ticket-stops">
            <div>
              <small>Origen</small>
              <strong>Pamplona</strong>
            </div>
            <div className="track">
              <BusFront size={19} />
            </div>
            <div>
              <small>Destino</small>
              <strong>Cúcuta</strong>
            </div>
          </div>
          <div className="ticket-bottom">
            <span>
              <Compass size={16} /> Norte de Santander
            </span>
            <i aria-hidden="true" />
          </div>
        </aside>
      </section>
      <section id="buscar" className="finder card">
        <h2>
          <SearchIcon /> Busca tu viaje
        </h2>
        <form onSubmit={search} className="search-form">
          <label>
            <span>
              <MapPin /> Origen
            </span>
            <input
              list="ciudades"
              required
              placeholder="Ciudad de salida"
              value={query.origin}
              onChange={(e) => change({ ...query, origin: e.target.value })}
            />
          </label>
          <button
            type="button"
            className="swap"
            aria-label="Intercambiar origen y destino"
            onClick={() =>
              change({
                ...query,
                origin: query.destination,
                destination: query.origin,
              })
            }
          >
            <ArrowDownUp size={18} />
          </button>
          <label>
            <span>
              <MapPin /> Destino
            </span>
            <input
              required
              list="ciudades"
              placeholder="Ciudad de llegada"
              value={query.destination}
              onChange={(e) =>
                change({ ...query, destination: e.target.value })
              }
            />
          </label>
          <datalist id="ciudades">
            {[...new Set(routes.flatMap((r) => [r.origin, r.destination]))].map(
              (c) => (
                <option key={c}>{c}</option>
              ),
            )}
          </datalist>
          <label>
            <span>
              <CalendarDays /> Fecha de salida
            </span>
            <input
              required
              type="date"
              min={day()}
              value={query.date}
              onChange={(e) => change({ ...query, date: e.target.value })}
            />
          </label>
          <button disabled={loading}>
            <SearchIcon size={17} />
            {loading ? 'Buscando…' : 'Buscar viajes'}
          </button>
        </form>
        {error && <Notice>{error}</Notice>}
      </section>
      {result && (
        <section className="section" aria-live="polite">
          <h2>Resultados de búsqueda</h2>
          {result.length === 0 ? (
            <Empty title="Sin viajes disponibles">
              Prueba otra fecha o intercambia el origen y el destino.
            </Empty>
          ) : (
            result.map((t) => {
              const free = t.available ?? seatsFor(t, orders).filter(
                (s) => s.state === 'Libre',
              ).length
              return (
                <article className="card result" key={t.id}>
                  <div>
                    <strong>
                      {clock(t.departure)} → {clock(t.arrival)}
                    </strong>
                    <p>
                      {t.origin} → {t.destination}
                    </p>
                  </div>
                  <div>
                    <Clock3 size={16} /> {duration(t.departure, t.arrival)}
                    <p>{free} sillas disponibles</p>
                  </div>
                  <div>
                    <strong>{money(t.price)}</strong>
                    <p>por pasajero</p>
                  </div>
                  <button disabled={!free} onClick={() => choose(t)}>
                    Seleccionar <ArrowRight size={16} />
                  </button>
                </article>
              )
            })
          )}
        </section>
      )}
      <section className="section" id="destinos">
        <p className="eyebrow">
          <Compass size={15} /> Explora Colombia
        </p>
        <h2>Destinos destacados</h2>
        <div className="cards">
          {routes.filter((_, i) => allRoutes || [0, 3, 4, 5, 7, 9].includes(i)).map((r, i) => (
            <button
              key={r.origin + '-' + r.destination}
              className={'destination tone-' + (i % 3)}
              onClick={() => {
                change({
                  origin: r.origin,
                  destination: r.destination,
                  date: day(Date.now() + 86400000),
                })
                document
                  .getElementById('buscar')
                  ?.scrollIntoView({ behavior: 'smooth' })
                document
                  .querySelector<HTMLInputElement>('#buscar input')
                  ?.focus({ preventScroll: true })
              }}
            >
              <span className="place-icon">
                <MapPin />
              </span>
              <span>
                <small>Desde {r.origin}</small>
                <strong>{r.destination}</strong>
              </span>
              <ArrowUpRight size={19} />
            </button>
          ))}
        </div>
        <button className="secondary" aria-expanded={allRoutes} onClick={() => setAllRoutes(!allRoutes)}>{allRoutes ? "Ver destacados" : "Ver las 20 conexiones"}</button>
      </section>
      <section className="benefits">
        <div>
          <SearchIcon />
          <h3>Consulta libre</h3>
          <p>Explora los horarios antes de iniciar sesión.</p>
        </div>
        <div>
          <Ticket />
          <h3>Tu silla, a tu gusto</h3>
          <p>Elige la ubicación de hasta cinco pasajeros.</p>
        </div>
        <div>
          <ShieldCheck />
          <h3>Compra informada</h3>
          <p>Revisa los valores y las condiciones antes del pago.</p>
        </div>
      </section>
    </main>
  )
}
