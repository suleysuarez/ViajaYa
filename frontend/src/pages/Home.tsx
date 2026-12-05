import { useEffect, useState, type FormEvent } from 'react'
import { useCities } from '../hooks/useCities'

import {
  ArrowDownUp,
  ArrowRight,
  BusFront,
  CalendarDays,
  Clock3,
  MapPin,
  Search as SearchIcon,
  ShieldCheck,
  Ticket,
} from 'lucide-react'

import type {
  Trip,
  Search,
} from '../types/travel'

import {
  clock,
  day,
  duration,
  money,
} from '../utils/format'

import { travelApi } from '../services/api'
import { Empty, Notice } from '../components/UI'

import './home-premium.css'

type FeaturedDestination = {
  name: string
  origin: string
  destination: string
  image?: string
}

const featuredDestinations: readonly FeaturedDestination[] = [
  {
    name: 'Medellín',
    origin: 'Bogotá',
    destination: 'Medellín',
  },
  {
    name: 'Cali',
    origin: 'Bogotá',
    destination: 'Cali',
  },
  {
    name: 'Cartagena',
    origin: 'Medellín',
    destination: 'Cartagena',
  },
  {
    name: 'Bogotá',
    origin: 'Medellín',
    destination: 'Bogotá',
  },
  {
    name: 'Bucaramanga',
    origin: 'Bogotá',
    destination: 'Bucaramanga',
  },
] as const

type Props = {
  choose: (t: Trip) => void
  initialRoute?: { origin: string; destination: string } | null
  onInitialRouteConsumed?: () => void
}

export function Home({
  choose,
  initialRoute,
  onInitialRouteConsumed,
}: Props) {

  const [query, setQuery] = useState<Search>({
    origin: '',
    destination: '',
    date: day(),
  })
  const cities = useCities([], true)

  const [result, setResult] = useState<Trip[] | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [activeCityField, setActiveCityField] = useState<'origin' | 'destination' | null>(null)

  function citySuggestions(field: 'origin' | 'destination') {
    const value = query[field].trim().toLocaleLowerCase()
    const matches = cities
      .filter((city) => city.toLocaleLowerCase().includes(value))
      .slice(0, 8)

    if (activeCityField !== field || cities.length === 0) return null

    return (
      <div id={field === 'origin' ? 'vy-origin-suggestions' : 'vy-destination-suggestions'} className="vy-city-suggestions" role="listbox" aria-label={field === 'origin' ? 'Ciudades de origen' : 'Ciudades de destino'}>
        {matches.length > 0 ? matches.map((city) => (
          <button
            type="button"
            role="option"
            aria-selected={false}
            key={city}
            onMouseDown={(event) => event.preventDefault()}
            onClick={() => {
              change({ ...query, [field]: city })
              setActiveCityField(null)
            }}
          >
            <MapPin size={15} />
            <span>{city}</span>
          </button>
        )) : (
          <p className="vy-city-empty">No encontramos esa ciudad</p>
        )}
      </div>
    )
  }

  useEffect(() => {
    if (!initialRoute) return
    setQuery((current) => ({
      ...current,
      ...initialRoute,
      date: day(Date.now() + 86400000),
    }))
    setResult(null)
    setError('')
    document.getElementById('buscar')?.scrollIntoView({ behavior: 'smooth' })
    onInitialRouteConsumed?.()
  }, [initialRoute, onInitialRouteConsumed])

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

        <div className="hero-copy">
          <p className="eyebrow"><span aria-hidden="true" />Transporte intermunicipal</p>
          <h1>
            Tu próximo viaje
            <br />
            <em>empieza aquí.</em>
          </h1>
        </div>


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

            <div className="vy-city-input-wrapper">
              <input
                className="vy-city-input"
                role="combobox"
                aria-autocomplete="list"
                aria-expanded={activeCityField === 'origin' && cities.length > 0}
                aria-controls="vy-origin-suggestions"
                required
                placeholder="¿Desde qué ciudad viajas?"
                value={query.origin}
                onFocus={() => setActiveCityField('origin')}
                onBlur={() => setActiveCityField(null)}
                onChange={(e) => {
                  change({ ...query, origin: e.target.value })
                  setActiveCityField('origin')
                }}
              />
              {citySuggestions('origin')}
            </div>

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

            <div className="vy-city-input-wrapper">
              <input
                className="vy-city-input"
                role="combobox"
                aria-autocomplete="list"
                aria-expanded={activeCityField === 'destination' && cities.length > 0}
                aria-controls="vy-destination-suggestions"
                required
                placeholder="¿A dónde quieres ir?"
                value={query.destination}
                onFocus={() => setActiveCityField('destination')}
                onBlur={() => setActiveCityField(null)}
                onChange={(e) => {
                  change({ ...query, destination: e.target.value })
                  setActiveCityField('destination')
                }}
              />
              {citySuggestions('destination')}
            </div>

          </label>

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

        <div className="featured-heading">
          <h2>Destinos</h2>
        </div>

        <div className="featured-destinations">
          {featuredDestinations.map(({ name, origin, destination, image }) => (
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
              {image && (
                <img
                  className="featured-destination-photo"
                  src={image}
                  alt=""
                  aria-hidden="true"
                  loading="lazy"
                />
              )}
              <span className="featured-destination-name">{name}</span>
            </button>
          ))}
        </div>

      </section>

      {/* Beneficios: tarjetas claras con etiquetas de valor y lectura rápida. */}
      <section className="benefits" aria-label="Beneficios de ViajaYa">
        <div className="benefits-list">
          <article className="benefit-card">
            <div className="benefit-card-top">
              <span className="benefit-icon" aria-hidden="true"><SearchIcon size={20} /></span>
              <span className="benefit-tag">Sin registro</span>
            </div>
            <div>
              <h3>Consulta libre</h3>
              <p>Explora los horarios y destinos disponibles antes de iniciar sesión.</p>
            </div>
          </article>

          <article className="benefit-card">
            <div className="benefit-card-top">
              <span className="benefit-icon" aria-hidden="true"><Ticket size={20} /></span>
              <span className="benefit-tag">Hasta 5 sillas</span>
            </div>
            <div>
              <h3>Tu silla, a tu gusto</h3>
              <p>Elige la ubicación de hasta cinco pasajeros en una misma compra.</p>
            </div>
          </article>

          <article className="benefit-card">
            <div className="benefit-card-top">
              <span className="benefit-icon" aria-hidden="true"><ShieldCheck size={20} /></span>
              <span className="benefit-tag">Total claridad</span>
            </div>
            <div>
              <h3>Compra informada</h3>
              <p>Revisa los valores y las condiciones antes de realizar el pago.</p>
            </div>
          </article>
        </div>
      </section>

    </main>
  )
}