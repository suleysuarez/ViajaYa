import { useState, type FormEvent } from 'react'
import { useCities } from '../hooks/useCities'
import adminBus from '../assets/images/admin-bus.webp'
import adminBus480 from '../assets/images/admin-bus-480.webp'
import adminBus800 from '../assets/images/admin-bus-800.webp'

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
  Building2,
  Church,
  Waves,
  Mountain,
  Landmark,
  ShieldCheck,
  Ticket,
} from 'lucide-react'

import type {
  Trip,
  Search,
} from '../types/travel'

import { routes } from '../data/destinos'

import {
  clock,
  day,
  duration,
  money,
} from '../utils/format'

import { travelApi } from '../services/api'
import { Empty, Notice } from '../components/UI'

import './home-premium.css'

const featuredDestinations = [
  {
    name: 'Medellín',
    origin: 'Bogotá',
    destination: 'Medellín',
    description: 'Montañas, cultura y ciudad de la eterna primavera.',
    Icon: Building2,
  },
  {
    name: 'Cali',
    origin: 'Bogotá',
    destination: 'Cali',
    description: 'Sabor, música y tradición del Valle.',
    Icon: Church,
  },
  {
    name: 'Cartagena',
    origin: 'Medellín',
    destination: 'Cartagena',
    description: 'Historia, murallas y mar Caribe.',
    Icon: Waves,
  },
  {
    name: 'Bogotá',
    origin: 'Medellín',
    destination: 'Bogotá',
    description: 'Cultura, gastronomía y grandes planes.',
    Icon: Landmark,
  },
  {
    name: 'Bucaramanga',
    origin: 'Bogotá',
    destination: 'Bucaramanga',
    description: 'Paisajes de montaña y naturaleza.',
    Icon: Mountain,
  },
] as const

type Props = {
  choose: (t: Trip) => void
}

export function Home({
  choose,
}: Props) {

  const [allRoutes, setAllRoutes] = useState(false)

  const [query, setQuery] = useState<Search>({
    origin: '',
    destination: '',
    date: day(),
  })
  const cities = useCities([], true)

  const [result, setResult] = useState<Trip[] | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  /* =========================================
     ACTUALIZAR BUSQUEDA
     ========================================= */

  function change(next: Search) {
    setQuery(next)
    setResult(null)
    setError('')
  }

  /* =========================================
     BUSCAR VIAJES
     ========================================= */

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
      setResult(await travelApi.search(query))
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="wrap home-shell">

      {/* =====================================
          PRESENTACION PRINCIPAL
          ===================================== */}

      <section className="hero">

        <div>

          <p className="eyebrow">
            <span />
            Transporte intermunicipal
          </p>

          <h1>
            Tu próximo viaje
            <br />
            <em>empieza aquí.</em>
          </h1>

          <p>
            Consulta rutas, compara horarios y
            encuentra tu próximo destino.
            Viaja por Colombia de manera sencilla.
          </p>

        </div>

        {/* IMAGEN REALISTA DEL BUS */}

        <aside className="home-bus-showcase">

          <div
            className="home-bus-glow"
            aria-hidden="true"
          />

          <img
            src={adminBus}
            srcSet={`${adminBus480} 480w, ${adminBus800} 800w, ${adminBus} 1200w`}
            sizes="(max-width: 640px) 90vw, (max-width: 1024px) 70vw, 520px"
            alt="Bus intermunicipal ViajaYa"
            className="home-bus-image"
            fetchPriority="high"
          />

          <div className="home-bus-label">

            <span className="home-bus-icon">
              <BusFront size={23} />
            </span>

            <div>
              <strong>Viaja por Colombia</strong>

              <small>
                Tu destino, tu próximo viaje.
              </small>
            </div>

          </div>

        </aside>

      </section>

      {/* =====================================
          BUSCADOR DE VIAJES
          ===================================== */}

      <section
        id="buscar"
        className="finder card"
      >

        <h2>
          <SearchIcon size={23} />
          Busca tu viaje
        </h2>

        <form
          onSubmit={search}
          className="search-form"
        >

          {/* ORIGEN */}

          <label>

            <span>
              <MapPin />
              Origen
            </span>

            <input
              list="ciudades"
              required
              placeholder="Ciudad de salida"
              value={query.origin}
              onChange={(e) =>
                change({
                  ...query,
                  origin: e.target.value,
                })
              }
            />

          </label>

          {/* INTERCAMBIAR CIUDADES */}

          <button
            type="button"
            className="swap"
            aria-label="Intercambiar origen y destino"
            title="Intercambiar origen y destino"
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

          {/* DESTINO */}

          <label>

            <span>
              <MapPin />
              Destino
            </span>

            <input
              required
              list="ciudades"
              placeholder="Ciudad de llegada"
              value={query.destination}
              onChange={(e) =>
                change({
                  ...query,
                  destination: e.target.value,
                })
              }
            />

          </label>

          {/* CIUDADES DISPONIBLES */}

          <datalist id="ciudades">

            {cities.map((c) => (
              <option key={c}>{c}</option>
            ))}

          </datalist>

          {/* FECHA DE SALIDA */}

          <label>

            <span>
              <CalendarDays />
              Fecha de salida
            </span>

            <input
              required
              type="date"
              min={day()}
              value={query.date}
              onChange={(e) =>
                change({
                  ...query,
                  date: e.target.value,
                })
              }
            />

          </label>

          {/* BOTON BUSCAR */}

          <button
            type="submit"
            disabled={loading}
          >

            <SearchIcon size={17} />

            {loading
              ? 'Buscando…'
              : 'Buscar viajes'}

          </button>

        </form>

        {error && (
          <Notice>{error}</Notice>
        )}

      </section>

      {/* =====================================
          RESULTADOS DE BUSQUEDA
          ===================================== */}

      {result && (

        <section
          className="section"
          aria-live="polite"
        >

          <p className="eyebrow">
            <BusFront size={16} />
            Encuentra tu próximo viaje
          </p>

          <h2>Resultados de búsqueda</h2>

          <p style={{ marginTop: 8 }}>
            {result.length}{' '}
            {result.length === 1
              ? 'viaje encontrado'
              : 'viajes encontrados'}
          </p>

          {result.length === 0 ? (

            <Empty title="Sin viajes disponibles">
              Prueba otra fecha o intercambia
              el origen y el destino.
            </Empty>

          ) : (

            result.map((t) => {

              const free = t.available ?? 0

              return (

                <article
                  className="card result"
                  key={t.id}
                >

                  {/* HORARIO Y RUTA */}

                  <div>

                    <strong>
                      {clock(t.departure)}
                      {' → '}
                      {clock(t.arrival)}
                    </strong>

                    <p>
                      {t.origin}
                      {' → '}
                      {t.destination}
                    </p>

                  </div>

                  {/* DURACION Y DISPONIBILIDAD */}

                  <div>

                    <Clock3 size={16} />

                    {' '}
                    {duration(
                      t.departure,
                      t.arrival,
                    )}

                    <p>
                      {free} sillas disponibles
                    </p>

                  </div>

                  {/* PRECIO */}

                  <div>

                    <strong>
                      {money(t.price)}
                    </strong>

                    <p>Por pasajero</p>

                  </div>

                  {/* SELECCIONAR VIAJE */}

                  <button
                    type="button"
                    disabled={!free}
                    onClick={() => choose(t)}
                  >

                    {free
                      ? 'Seleccionar'
                      : 'Sin disponibilidad'}

                    <ArrowRight size={16} />

                  </button>

                </article>

              )
            })

          )}

        </section>

      )}

      {/* =====================================
          DESTINOS DESTACADOS
          ===================================== */}

      <section
        className="section"
        id="destinos"
      >

        <p className="eyebrow">
          <Compass size={15} />
          Explora Colombia
        </p>

        <h2>Destinos destacados</h2>

        <p style={{ marginTop: 8 }}>
          Encuentra nuevas rutas y planea
          tu próximo viaje.
        </p>

        <div className="featured-destinations">

          {featuredDestinations.map(({ name, origin, destination, description, Icon }) => (
            <button
              type="button"
              key={name}
              className="featured-destination"
              onClick={() => {
                change({
                  origin,
                  destination,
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
              <span className="featured-destination-art" aria-hidden="true">
                <Icon size={48} strokeWidth={1.55} />
                <span className="featured-destination-horizon" />
              </span>

              <span className="featured-destination-copy">
                <small>Desde {origin}</small>
                <strong>{name}</strong>
                <span>{description}</span>
              </span>

              <span className="featured-destination-arrow" aria-hidden="true">
                <ArrowUpRight size={19} />
              </span>
            </button>
          ))}

        </div>

        <button
          type="button"
          className="secondary"
          aria-expanded={allRoutes}
          onClick={() => setAllRoutes(!allRoutes)}
        >
          <Compass size={17} />
          {allRoutes ? 'Ver destacados' : 'Ver las 20 conexiones'}
        </button>

        {allRoutes && (
          <div className="connection-list">
            {routes.map((route) => (
              <button
                type="button"
                key={route.origin + '-' + route.destination}
                onClick={() => {
                  change({
                    origin: route.origin,
                    destination: route.destination,
                    date: day(Date.now() + 86400000),
                  })
                  document.getElementById('buscar')?.scrollIntoView({ behavior: 'smooth' })
                }}
              >
                <span>Desde {route.origin}</span>
                <ArrowRight size={15} />
                <strong>{route.destination}</strong>
              </button>
            ))}
          </div>
        )}

      </section>

      {/* =====================================
          BENEFICIOS DE VIAJAYA
          ===================================== */}

      <section className="benefits">

        <div>

          <SearchIcon size={23} />

          <h3>Consulta libre</h3>

          <p>
            Explora los horarios y destinos
            antes de iniciar sesión.
          </p>

        </div>

        <div>

          <Ticket size={23} />

          <h3>Tu silla, a tu gusto</h3>

          <p>
            Elige la ubicación de hasta cinco
            pasajeros en una misma compra.
          </p>

        </div>

        <div>

          <ShieldCheck size={23} />

          <h3>Compra informada</h3>

          <p>
            Revisa los valores y las condiciones
            antes de realizar el pago.
          </p>

        </div>

      </section>

    </main>
  )
}