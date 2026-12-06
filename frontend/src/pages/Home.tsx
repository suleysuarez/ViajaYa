import { useEffect, useState, type FormEvent } from 'react'
import { useCities } from '../hooks/useCities'

import {
  ArrowDownUp,
  ArrowRight,
  BusFront,
  CalendarDays,
  Clock3,
  Compass,
  ChevronLeft,
  ChevronRight,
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

import { isRegionalRoute, normalizeCity, displayCity, regionalCities } from '../data/destinos'
import { travelApi } from '../services/api'
import { cloudinaryUrl } from '../utils/cloudinary'
import { Notice } from '../components/UI'

import './home-premium.css'

type FeaturedDestination = {
  name: string
  origin: string
  destination: string
  image?: string
}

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
  const registeredCities = useCities([], true)
  const cities = regionalCities.map((city) =>
    registeredCities.find((registered) =>
      normalizeCity(registered) === normalizeCity(city)
    ) ?? city
  )
  const [featured, setFeatured] = useState<readonly FeaturedDestination[]>([])

  useEffect(() => {
    let active = true
    travelApi.routes()
      .then((routes) => {
        if (!active) return
        const regional = routes.filter((route) =>
          isRegionalRoute(route.origen, route.destino)
        )

        const selected = new Map<string, FeaturedDestination>()

        for (const route of regional) {
          const key = normalizeCity(route.destino)
          const previous = selected.get(key)

          if (!previous || (!previous.image && route.imagen_url)) {
            selected.set(key, {
              name: displayCity(route.destino),
              origin: route.origen,
              destination: route.destino,
              image: route.imagen_url ?? undefined,
            })
          }
        }

        const priority = ['cucuta', 'pamplona', 'ocana', 'chinacota', 'mutiscua']

        setFeatured(
          [...selected.values()].sort((a, b) => {
            const rank = (name: string) => {
              const index = priority.indexOf(normalizeCity(name))
              return index < 0 ? priority.length : index
            }
            return rank(a.name) - rank(b.name)
          }).slice(0, 5)
        )
      })
      .catch(() => undefined)
    return () => { active = false }
  }, [])

  const [result, setResult] = useState<Trip[] | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [activeCityField, setActiveCityField] = useState<'origin' | 'destination' | null>(null)
  const [calendarOpen, setCalendarOpen] = useState(false)
  const [calendarMonth, setCalendarMonth] = useState(() => {
    const [year, month] = query.date.split('-').map(Number)
    return new Date(year, month - 1, 1)
  })

  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const selectedDate = new Date(`${query.date}T00:00:00`)
  const monthNames = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
  const weekDays = ['Do', 'Lu', 'Ma', 'Mi', 'Ju', 'Vi', 'Sá']
  const firstWeekday = new Date(calendarMonth.getFullYear(), calendarMonth.getMonth(), 1).getDay()
  const daysInMonth = new Date(calendarMonth.getFullYear(), calendarMonth.getMonth() + 1, 0).getDate()
  const calendarCells = [
    ...Array.from({ length: firstWeekday }, () => null),
    ...Array.from({ length: daysInMonth }, (_, index) => index + 1),
  ]
  while (calendarCells.length % 7 !== 0) calendarCells.push(null)

  function chooseCalendarDate(date: Date) {
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const dayOfMonth = String(date.getDate()).padStart(2, '0')
    change({ ...query, date: `${year}-${month}-${dayOfMonth}` })
    setCalendarMonth(new Date(year, date.getMonth(), 1))
    setCalendarOpen(false)
  }

  function quickCalendarDate(offset: number) {
    const date = new Date(today)
    date.setDate(date.getDate() + offset)
    chooseCalendarDate(date)
  }

  function citySuggestions(field: 'origin' | 'destination') {
    const value = query[field].trim().toLocaleLowerCase()
    const matches = cities
      .filter((city) => normalizeCity(displayCity(city)).includes(normalizeCity(value)))
      .slice(0, 40)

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
            <span>{displayCity(city)}</span>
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

  async function executeSearch(criteria: Search) {
    setError('')
    setResult(null)
    setLoading(true)

    try {
      setResult(await travelApi.search(criteria))
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  async function search(e: FormEvent) {
    e.preventDefault()

    if (
      query.origin.trim().toLocaleLowerCase() ===
      query.destination.trim().toLocaleLowerCase()
    ) {
      setError('Elige dos ciudades diferentes.')
      return
    }

    await executeSearch(query)
  }

  function swapSearchRoute() {
    const next: Search = {
      ...query,
      origin: query.destination,
      destination: query.origin,
    }
    setQuery(next)
    void executeSearch(next)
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

          <label className="vy-date-field">

            <span>
              <CalendarDays />
              Fecha de salida
            </span>

            <div className="vy-date-picker">
              <button
                id="vy-search-date"
                type="button"
                className="vy-date-trigger"
                aria-haspopup="dialog"
                aria-expanded={calendarOpen}
                aria-label={`Fecha de salida: ${selectedDate.toLocaleDateString('es-CO', { day: 'numeric', month: 'long', year: 'numeric' })}`}
                onClick={() => {
                  const [year, month] = query.date.split('-').map(Number)
                  setCalendarMonth(new Date(year, month - 1, 1))
                  setCalendarOpen((open) => !open)
                }}
              >
                <span>{selectedDate.toLocaleDateString('es-CO', { day: 'numeric', month: 'short', year: 'numeric' })}</span>
                <CalendarDays size={18} aria-hidden="true" />
              </button>

              {calendarOpen && (
                <div className="vy-calendar-popover" role="dialog" aria-label="Seleccionar fecha de viaje">
                  <div className="vy-calendar-header">
                    <div>
                      <span className="vy-calendar-kicker">Fecha de viaje</span>
                      <strong>{monthNames[calendarMonth.getMonth()]} {calendarMonth.getFullYear()}</strong>
                    </div>
                    <div className="vy-calendar-navigation">
                      <button
                        type="button"
                        aria-label="Mes anterior"
                        disabled={calendarMonth.getFullYear() === today.getFullYear() && calendarMonth.getMonth() === today.getMonth()}
                        onClick={() => setCalendarMonth(new Date(calendarMonth.getFullYear(), calendarMonth.getMonth() - 1, 1))}
                      >
                        <ChevronLeft size={17} />
                      </button>
                      <button
                        type="button"
                        aria-label="Mes siguiente"
                        onClick={() => setCalendarMonth(new Date(calendarMonth.getFullYear(), calendarMonth.getMonth() + 1, 1))}
                      >
                        <ChevronRight size={17} />
                      </button>
                    </div>
                  </div>

                  <div className="vy-calendar-quickdates">
                    <button type="button" onClick={() => quickCalendarDate(0)}>Hoy</button>
                    <button type="button" onClick={() => quickCalendarDate(1)}>Mañana</button>
                    <button type="button" onClick={() => quickCalendarDate(7)}>En 1 semana</button>
                  </div>

                  <div className="vy-calendar-grid vy-calendar-weekdays" aria-hidden="true">
                    {weekDays.map((name) => <span key={name}>{name}</span>)}
                  </div>
                  <div className="vy-calendar-grid" role="group" aria-label="Días del mes">
                    {calendarCells.map((date, index) => {
                      if (date === null) return <span className="vy-calendar-blank" key={`blank-${index}`} />
                      const cellDate = new Date(calendarMonth.getFullYear(), calendarMonth.getMonth(), date)
                      const isPast = cellDate < today
                      const isSelected = cellDate.toDateString() === selectedDate.toDateString()
                      const isToday = cellDate.toDateString() === today.toDateString()
                      return (
                        <button
                          type="button"
                          key={date}
                          disabled={isPast}
                          aria-pressed={isSelected}
                          aria-label={cellDate.toLocaleDateString('es-CO', { day: 'numeric', month: 'long', year: 'numeric' })}
                          className={[`vy-calendar-day`, isSelected && 'is-selected', isToday && 'is-today'].filter(Boolean).join(' ')}
                          onClick={() => chooseCalendarDate(cellDate)}
                        >
                          {date}
                        </button>
                      )
                    })}
                  </div>

                  <div className="vy-calendar-footer">
                    <button
                      type="button"
                      className="vy-calendar-clear"
                      onClick={() => {
                        change({ ...query, date: day() })
                        setCalendarMonth(new Date(today.getFullYear(), today.getMonth(), 1))
                      }}
                    >
                      Borrar
                    </button>
                    <span className="vy-calendar-selected-date">
                      {selectedDate.toLocaleDateString('es-CO', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })}
                    </span>
                    <button
                      type="button"
                      className="vy-calendar-today"
                      onClick={() => quickCalendarDate(0)}
                    >
                      Hoy
                    </button>
                  </div>
                </div>
              )}
            </div>

            <input type="hidden" name="date" value={query.date} required />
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
            {result.length === 1
              ? '1 viaje encontrado'
              : `${result.length} viajes encontrados`}
          </p>

          {result.length === 0 ? (

            <div className="vy-empty-results" role="status">
              <div className="vy-empty-results-glow vy-empty-results-glow-left" aria-hidden="true" />
              <div className="vy-empty-results-glow vy-empty-results-glow-right" aria-hidden="true" />
              <div className="vy-empty-results-glow vy-empty-results-glow-center" aria-hidden="true" />
              <div className="vy-empty-results-content">
                <div className="vy-empty-results-icon" aria-hidden="true">
                  <Compass size={29} strokeWidth={1.8} />
                </div>
                <h3>Sin viajes disponibles</h3>
                <p>
                  Prueba otra fecha o intercambia el origen y el destino para ver nuevas salidas intermunicipales.
                </p>
                <div className="vy-empty-results-actions">
                  <button
                    type="button"
                    className="vy-empty-primary"
                    onClick={() => setCalendarOpen(true)}
                  >
                    <CalendarDays size={16} />
                    Probar otra fecha
                  </button>
                  <button
                    type="button"
                    className="vy-empty-secondary"
                    onClick={swapSearchRoute}
                    disabled={loading}
                  >
                    <ArrowDownUp size={16} />
                    Intercambiar origen y destino
                  </button>
                </div>
              </div>
            </div>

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
                    {t.busImageUrl && (
                      <img
                        className="result-bus-photo"
                        src={cloudinaryUrl(t.busImageUrl, { ancho: 320 })}
                        alt={`Bus ${t.bus}`}
                        loading="lazy"
                        onError={(event) => { event.currentTarget.hidden = true }}
                      />
                    )}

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
          <h2>Destinos de Norte de Santander</h2>
        </div>

        <div className="featured-destinations">
          {featured.map(({ name, origin, destination, image }) => (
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
                  src={cloudinaryUrl(image, { ancho: 480 })}
                  alt={`Paisaje de ${destination}`}
                  loading="lazy"
                  onError={(event) => { event.currentTarget.hidden = true }}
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
          {[
            {
              icon: SearchIcon,
              tag: 'Sin registro',
              title: 'Consulta libre',
              description: 'Explora los horarios y destinos disponibles antes de iniciar sesión.',
            },
            {
              icon: Ticket,
              tag: 'Hasta 5 sillas',
              title: 'Tu silla, a tu gusto',
              description: 'Elige la ubicación de hasta cinco pasajeros en una misma compra.',
            },
            {
              icon: ShieldCheck,
              tag: 'Total claridad',
              title: 'Compra informada',
              description: 'Revisa los valores y las condiciones antes de realizar el pago.',
            },
          ].map(({ icon: BenefitIcon, tag, title, description }) => (
            <article className="benefit-card" key={title}>
              <div className="benefit-card-top">
                <span className="benefit-icon" aria-hidden="true">
                  <BenefitIcon size={20} />
                </span>
                <span className="benefit-tag">{tag}</span>
              </div>
              <div>
                <h3>{title}</h3>
                <p>{description}</p>
              </div>
            </article>
          ))}
        </div>
      </section>

    </main>
  )
}