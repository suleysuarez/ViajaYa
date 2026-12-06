/* =============================================================================
   TRIP SEARCH FORM · buscador de viajes (origen, destino y fecha)
   -----------------------------------------------------------------------------
   Mismo aspecto y comportamiento que el buscador de «Buscar viajes» (Home):

   - Ciudades con lista de sugerencias (sin tildes ni mayúsculas) y teclado:
     flechas para recorrer, Enter para elegir y Esc para cerrar.
   - Botón para intercambiar origen y destino.
   - Calendario propio con «Hoy», «Mañana» y «En 1 semana». No permite
     fechas pasadas y Esc lo cierra devolviendo el foco al botón de la fecha.

   Lo usa «Mis viajes» (PurchaseFlow). El componente NO consulta el backend:
   recibe las ciudades y el formulario desde afuera.

   Estilos: ./trip-search.css (prefijo .tsf)
   ============================================================================= */

import {
  useEffect,
  useId,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react'

import {
  ArrowDownUp,
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  MapPin,
  Search,
} from 'lucide-react'

import { displayCity, normalizeCity } from '../data/destinos'
import { day } from '../utils/format'

import './trip-search.css'

export type TripSearchValues = {
  origin: string
  destination: string
  date: string
}

type Field = 'origin' | 'destination'

type Props = {
  form: TripSearchValues
  onChange: (form: TripSearchValues) => void
  onSubmit: (e: FormEvent) => void
  loading: boolean
  error?: string
  cities: string[]
}

const MONTHS = [
  'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
  'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
]
const WEEK_DAYS = ['Do', 'Lu', 'Ma', 'Mi', 'Ju', 'Vi', 'Sá']

/** Convierte «2026-12-06» en una fecha local a medianoche. */
const parseDay = (value: string) => new Date(`${value}T00:00:00`)

/** Convierte una fecha local en «2026-12-06». */
function toDay(date: Date) {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const dayOfMonth = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${dayOfMonth}`
}

const longDate = (date: Date) =>
  date.toLocaleDateString('es-CO', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })

export function TripSearchForm({
  form,
  onChange,
  onSubmit,
  loading,
  error,
  cities,
}: Props) {
  const uid = useId()
  const listId = (field: Field) => `${uid}-${field}-list`
  const optionId = (field: Field, index: number) =>
    `${listId(field)}-${index}`
  const dateButtonId = `${uid}-date`

  const [activeField, setActiveField] = useState<Field | null>(null)
  const [activeOption, setActiveOption] = useState(-1)
  const [calendarOpen, setCalendarOpen] = useState(false)

  const today = new Date()
  today.setHours(0, 0, 0, 0)

  const selected = parseDay(form.date)
  const [month, setMonth] = useState(
    () => new Date(selected.getFullYear(), selected.getMonth(), 1),
  )

  /* ----- Ciudades ----- */

  function matches(field: Field) {
    const text = normalizeCity(form[field])

    return cities
      .filter((city) => normalizeCity(displayCity(city)).includes(text))
      .slice(0, 40)
  }

  function pickCity(field: Field, city: string) {
    onChange({ ...form, [field]: city })
    setActiveField(null)
    setActiveOption(-1)
  }

  /* El foco se queda en el campo (aria-activedescendant): las opciones no son
     paradas de Tab. */
  function cityKeys(field: Field, event: KeyboardEvent<HTMLInputElement>) {
    const list = matches(field)
    const open = activeField === field && list.length > 0

    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      if (!list.length) return

      const down = event.key === 'ArrowDown'
      setActiveField(field)
      setActiveOption((current) =>
        current < 0 || current >= list.length
          ? down ? 0 : list.length - 1
          : (current + (down ? 1 : -1) + list.length) % list.length,
      )
    } else if (event.key === 'Enter' && open && list[activeOption]) {
      event.preventDefault()
      pickCity(field, list[activeOption])
    } else if (event.key === 'Escape' && open) {
      event.preventDefault()
      setActiveField(null)
      setActiveOption(-1)
    }
  }

  /* La opción activa siempre queda a la vista dentro de la lista. */
  useEffect(() => {
    if (!activeField || activeOption < 0) return

    document
      .getElementById(optionId(activeField, activeOption))
      ?.scrollIntoView?.({ block: 'nearest' })
    // optionId depende solo de uid
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeField, activeOption])

  function suggestions(field: Field) {
    if (activeField !== field || cities.length === 0) return null

    const list = matches(field)

    return (
      <div
        id={listId(field)}
        className="tsf__list"
        role="listbox"
        tabIndex={-1}
        aria-label={field === 'origin' ? 'Ciudades de origen' : 'Ciudades de destino'}
      >
        {list.length > 0 ? (
          list.map((city, index) => (
            <button
              type="button"
              role="option"
              id={optionId(field, index)}
              tabIndex={-1}
              aria-selected={index === activeOption}
              key={city}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => pickCity(field, city)}
            >
              <MapPin size={15} aria-hidden="true" />
              <span>{displayCity(city)}</span>
            </button>
          ))
        ) : (
          <p className="tsf__empty">No encontramos esa ciudad</p>
        )}
      </div>
    )
  }

  function cityField(field: Field, label: string, placeholder: string) {
    return (
      <label className={`tsf__field tsf__field--${field}`}>
        <span className="tsf__label">
          <MapPin aria-hidden="true" />
          {label}
        </span>

        <div className="tsf__control">
          <input
            className="tsf__input"
            role="combobox"
            aria-label={label}
            aria-autocomplete="list"
            aria-expanded={activeField === field && cities.length > 0}
            aria-controls={listId(field)}
            aria-activedescendant={
              activeField === field && activeOption >= 0
                ? optionId(field, activeOption)
                : undefined
            }
            autoComplete="off"
            required
            placeholder={placeholder}
            value={form[field]}
            onFocus={() => {
              setActiveField(field)
              setActiveOption(-1)
            }}
            onBlur={() => setActiveField(null)}
            onKeyDown={(e) => cityKeys(field, e)}
            onChange={(e) => {
              onChange({ ...form, [field]: e.target.value })
              setActiveField(field)
              setActiveOption(-1)
            }}
          />
          {suggestions(field)}
        </div>
      </label>
    )
  }

  /* ----- Calendario ----- */

  const firstWeekday = new Date(month.getFullYear(), month.getMonth(), 1).getDay()
  const daysInMonth = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate()
  const cells: Array<number | null> = [
    ...Array.from({ length: firstWeekday }, () => null),
    ...Array.from({ length: daysInMonth }, (_, i) => i + 1),
  ]
  while (cells.length % 7 !== 0) cells.push(null)

  const isCurrentMonth =
    month.getFullYear() === today.getFullYear() &&
    month.getMonth() === today.getMonth()

  function chooseDate(date: Date) {
    onChange({ ...form, date: toDay(date) })
    setMonth(new Date(date.getFullYear(), date.getMonth(), 1))
    setCalendarOpen(false)
  }

  function quickDate(offset: number) {
    const date = new Date(today)
    date.setDate(date.getDate() + offset)
    chooseDate(date)
  }

  function swap() {
    onChange({ ...form, origin: form.destination, destination: form.origin })
  }

  return (
    <form className="tsf" onSubmit={onSubmit}>
      {cityField('origin', 'Origen', '¿Desde qué ciudad viajas?')}

      <button
        type="button"
        className="tsf__swap"
        aria-label="Intercambiar origen y destino"
        title="Intercambiar origen y destino"
        onClick={swap}
      >
        <ArrowDownUp size={18} aria-hidden="true" />
      </button>

      {cityField('destination', 'Destino', '¿A dónde quieres ir?')}

      {/* FECHA */}
      <div className="tsf__field tsf__field--date">
        <span className="tsf__label">
          <CalendarDays aria-hidden="true" />
          Fecha de salida
        </span>

        <div
          className="tsf__control"
          onKeyDown={(event) => {
            // Esc cierra el calendario y devuelve el foco al botón de la fecha
            if (event.key === 'Escape' && calendarOpen) {
              event.stopPropagation()
              setCalendarOpen(false)
              document.getElementById(dateButtonId)?.focus()
            }
          }}
        >
          <button
            id={dateButtonId}
            type="button"
            className="tsf__date"
            aria-haspopup="dialog"
            aria-expanded={calendarOpen}
            aria-label={`Fecha de salida: ${longDate(selected)}`}
            onClick={() => {
              setMonth(new Date(selected.getFullYear(), selected.getMonth(), 1))
              setCalendarOpen((open) => !open)
            }}
          >
            <span>{longDate(selected)}</span>
            <CalendarDays size={18} aria-hidden="true" />
          </button>

          {calendarOpen && (
            <div
              className="tsf__calendar"
              role="dialog"
              aria-label="Seleccionar fecha de viaje"
            >
              <div className="tsf__cal-head">
                <div>
                  <span className="tsf__cal-kicker">Fecha de viaje</span>
                  <strong>
                    {MONTHS[month.getMonth()]} {month.getFullYear()}
                  </strong>
                </div>

                <div className="tsf__cal-nav">
                  <button
                    type="button"
                    aria-label="Mes anterior"
                    disabled={isCurrentMonth}
                    onClick={() =>
                      setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))
                    }
                  >
                    <ChevronLeft size={17} aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    aria-label="Mes siguiente"
                    onClick={() =>
                      setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))
                    }
                  >
                    <ChevronRight size={17} aria-hidden="true" />
                  </button>
                </div>
              </div>

              <div className="tsf__cal-quick">
                <button type="button" onClick={() => quickDate(0)}>Hoy</button>
                <button type="button" onClick={() => quickDate(1)}>Mañana</button>
                <button type="button" onClick={() => quickDate(7)}>En 1 semana</button>
              </div>

              <div className="tsf__cal-grid tsf__cal-weekdays" aria-hidden="true">
                {WEEK_DAYS.map((name) => (
                  <span key={name}>{name}</span>
                ))}
              </div>

              <div className="tsf__cal-grid" role="group" aria-label="Días del mes">
                {cells.map((date, index) => {
                  if (date === null) {
                    return <span className="tsf__cal-blank" key={`blank-${index}`} />
                  }

                  const cell = new Date(month.getFullYear(), month.getMonth(), date)
                  const isSelected = cell.toDateString() === selected.toDateString()
                  const isToday = cell.toDateString() === today.toDateString()

                  return (
                    <button
                      type="button"
                      key={date}
                      disabled={cell < today}
                      aria-pressed={isSelected}
                      aria-label={cell.toLocaleDateString('es-CO', {
                        day: 'numeric',
                        month: 'long',
                        year: 'numeric',
                      })}
                      className={[
                        'tsf__cal-day',
                        isSelected && 'is-selected',
                        isToday && 'is-today',
                      ].filter(Boolean).join(' ')}
                      onClick={() => chooseDate(cell)}
                    >
                      {date}
                    </button>
                  )
                })}
              </div>

              <div className="tsf__cal-foot">
                <button
                  type="button"
                  className="tsf__cal-clear"
                  onClick={() => {
                    onChange({ ...form, date: day() })
                    setMonth(new Date(today.getFullYear(), today.getMonth(), 1))
                  }}
                >
                  Borrar
                </button>
                <span>
                  {selected.toLocaleDateString('es-CO', {
                    weekday: 'short',
                    day: 'numeric',
                    month: 'short',
                    year: 'numeric',
                  })}
                </span>
                <button
                  type="button"
                  className="tsf__cal-today"
                  onClick={() => quickDate(0)}
                >
                  Hoy
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      <button type="submit" className="tsf__submit" disabled={loading}>
        <Search size={18} aria-hidden="true" />
        {loading ? 'Buscando…' : 'Buscar viajes'}
      </button>

      {error && (
        <p className="tsf__error" role="alert">
          {error}
        </p>
      )}
    </form>
  )
}