/* =============================================================================
   MIS COMPRAS (área del cliente)
   -----------------------------------------------------------------------------
   Esta pantalla tiene dos partes:

   1. <EligeViaje />   Buscar salidas, elegir sillas y reservar (API real).
   2. Historial        Compras del cliente: pago, cancelación y paginación.

   Estilos: ./mis-compras.css
   - Prefijo .ev-  →  parte "Elige tu viaje y tu asiento".
   - Prefijo .mc-  →  historial de compras.
   ============================================================================= */

import { useEffect, useRef, useState, type FormEvent, type RefObject } from 'react'

import {
  Accessibility,
  ArrowLeft,
  ArrowRight,
  Armchair,
  CalendarDays,
  Check,
  ChevronLeft,
  ChevronRight,
  ChevronsUp,
  CircleAlert,
  CreditCard,
  Info,
  MapPin,
  Search,
  Star,
  Ticket as TicketIcon,
  XCircle,
} from 'lucide-react'

import { apiRequest, travelApi, type Token } from '../services/api'
import type { Seat, Trip } from '../types/travel'
import { clock, dateLabel, day, duration, go, money } from '../utils/format'

import './MisCompras.css'

/* =============================================================================
   CONSTANTES Y TIPOS
   ============================================================================= */

/** Máximo de sillas por compra. */
const MAX_SEATS = 5

/** Compras por página en el historial. */
const PAGE_SIZE = 20

/** Ciudades sugeridas en el buscador. */
const CITIES = [
  'Cúcuta',
  'Pamplona',
  'Ocaña',
  'Tibú',
  'Villa del Rosario',
  'Los Patios',
  'Chinácota',
  'Ábrego',
  'Sardinata',
  'Convención',
]

type SeatKind = 'acc' | 'vip' | 'std'

const KIND_LABEL: Record<SeatKind, string> = {
  acc: 'Discapacitados',
  vip: 'VIP',
  std: 'Normal',
}

type Ticket = {
  clase_pasaje?: 'NORMAL' | 'PREMIUM' | null
  id_tiquete: number
  codigo: string
  origen: string
  destino: string
  salida: string
  nombre_pasajero: string
  numero_silla: number
  estado: string
  valor: number
}

type Order = {
  id_compra: number
  estado: string
  total: number
  fecha_expiracion: string
  tiquetes: Ticket[]
  pagos: {
    id_pago: number
    estado: string
    metodo: string
  }[]
}

type RefundQuote = {
  id: number
  monto_reembolso: number
  porcentaje_reembolso: number
}

type SearchQuery = {
  origin: string
  destination: string
  date: string
}

/* =============================================================================
   UTILIDADES
   ============================================================================= */

/** Normaliza un texto para comparar ciudades (sin tildes ni mayúsculas). */
const normalize = (value: string) =>
  value
    .trim()
    .toLocaleLowerCase('es')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')

/** Las fechas del backend vienen en hora local de Colombia. */
const toTimestamp = (value: string) => Date.parse(value + '-05:00')

/** Clase CSS de la etiqueta según el estado de la compra o del tiquete. */
function badgeClass(state: string) {
  if (state === 'PAGADA' || state === 'ACTIVO') return 'mc-badge mc-badge--ok'
  if (state === 'PENDIENTE') return 'mc-badge mc-badge--wait'

  if (
    state === 'EXPIRADA' ||
    state === 'CANCELADO' ||
    state === 'CANCELADA' ||
    state === 'ABANDONADA'
  ) {
    return 'mc-badge mc-badge--bad'
  }

  return 'mc-badge'
}

/** Color lateral de la tarjeta según el estado de la compra. */
function orderTone(state: string) {
  const tone = badgeClass(state)

  if (tone.includes('--ok')) return 'mc-order--ok'
  if (tone.includes('--wait')) return 'mc-order--wait'
  if (tone.includes('--bad')) return 'mc-order--bad'

  return ''
}

/** Fila 1: discapacidad · Fila 2: VIP (o silla premium) · resto: normal. */
function seatKind(rowIndex: number, seat: Seat): SeatKind {
  if (rowIndex === 0) return 'acc'
  if (rowIndex === 1 || seat.premium) return 'vip'
  return 'std'
}

/** Agrupa las sillas en filas de 4 (2 + pasillo + 2). */
function groupInRows(seats: Seat[]) {
  const rows: Seat[][] = []

  for (let i = 0; i < seats.length; i += 4) {
    rows.push(seats.slice(i, i + 4))
  }

  return rows
}

/* =============================================================================
   PARTE 1 · ELIGE TU VIAJE Y TU ASIENTO
   ============================================================================= */

/* ---------- Encabezado ---------- */

function Hero() {
  return (
    <section className="ev-hero" aria-label="Encabezado">
      <div className="ev-herotxt ev-up ev-d1">
        <div className="ev-eyebrow">
          <i />
          Transporte intermunicipal
        </div>

        <h1>
          <span>Comienza una nueva</span>
          <strong>
            aventura<b>.</b>
          </strong>
        </h1>

        <svg className="ev-swoosh" viewBox="0 0 300 18" aria-hidden="true">
          <path d="M4 14C70 2 190 2 296 9" />
        </svg>

        <span className="ev-region">
          <MapPin size={18} aria-hidden="true" />
          Norte de Santander
        </span>
      </div>
    </section>
  )
}

/* ---------- Buscador de ruta ---------- */

function RouteSearch({
  form,
  onChange,
  onSubmit,
  loading,
  error,
}: {
  form: SearchQuery
  onChange: (form: SearchQuery) => void
  onSubmit: (e: FormEvent) => void
  loading: boolean
  error: string
}) {
  return (
    <form className="ev-glass ev-search ev-up ev-d2" onSubmit={onSubmit}>
      <label className="ev-field">
        <MapPin size={22} aria-hidden="true" />
        <span>
          Origen
          <input
            list="ev-ciudades"
            value={form.origin}
            placeholder="Ciudad de salida"
            onChange={(e) => onChange({ ...form, origin: e.target.value })}
            required
          />
        </span>
      </label>

      <label className="ev-field">
        <MapPin size={22} aria-hidden="true" />
        <span>
          Destino
          <input
            list="ev-ciudades"
            value={form.destination}
            placeholder="Ciudad de llegada"
            onChange={(e) => onChange({ ...form, destination: e.target.value })}
            required
          />
        </span>
      </label>

      <label className="ev-field">
        <CalendarDays size={22} aria-hidden="true" />
        <span>
          Fecha de salida
          <input
            type="date"
            value={form.date}
            min={day()}
            onChange={(e) => onChange({ ...form, date: e.target.value })}
            required
          />
        </span>
      </label>

      <button type="submit" className="ev-btn-red ev-searchbtn" disabled={loading}>
        <Search size={20} aria-hidden="true" />
        {loading ? 'Buscando…' : 'Buscar viajes'}
      </button>

      <datalist id="ev-ciudades">
        {CITIES.map((c) => (
          <option key={c} value={c} />
        ))}
      </datalist>

      {error && (
        <p className="ev-msg ev-msg--bad" role="alert">
          {error}
        </p>
      )}
    </form>
  )
}

/* ---------- Pasos de la compra ---------- */

function Stepper({ stage }: { stage: 1 | 2 | 3 }) {
  const items = ['Selecciona tu viaje', 'Elige tu silla', 'Confirma y paga']

  return (
    <ol className="ev-stepper" aria-label="Pasos de la compra">
      {items.map((label, i) => {
        const n = i + 1
        const state = n < stage ? 'ev-done' : n === stage ? 'ev-on' : ''

        return (
          <li
            key={label}
            className={state}
            aria-current={n === stage ? 'step' : undefined}
          >
            <b>{n < stage ? <Check size={18} strokeWidth={3} aria-hidden="true" /> : n}</b>
            {label}
            {n < 3 && <span className="ev-line" aria-hidden="true" />}
          </li>
        )
      })}
    </ol>
  )
}

/* ---------- Selector de salidas ---------- */

function TripPicker({
  trips,
  query,
  tripId,
  loading,
  onSelect,
}: {
  trips: Trip[]
  query: SearchQuery
  tripId: string
  loading: boolean
  onSelect: (id: string) => void
}) {
  const cheapest = trips.length ? Math.min(...trips.map((t) => t.price)) : 0
  const dateText = dateLabel(Date.parse(query.date + 'T12:00:00-05:00'))

  return (
    <section className="ev-deps" aria-labelledby="ev-t-salidas">
      <h2 id="ev-t-salidas">
        {query.origin} → {query.destination}
        <small>
          {trips.length} {trips.length === 1 ? 'salida' : 'salidas'} el {dateText}
        </small>
      </h2>

      {loading ? (
        <p className="ev-empty" role="status">
          Buscando salidas…
        </p>
      ) : !trips.length ? (
        <p className="ev-empty">
          No hay salidas para esa ruta y fecha. Prueba con otra.
        </p>
      ) : (
        <div className="ev-deplist" role="radiogroup" aria-label="Salidas disponibles">
          {trips.map((t) => (
            <label
              key={t.id}
              className={'ev-dep' + (t.id === tripId ? ' ev-is-sel' : '')}
            >
              <input
                type="radio"
                name="ev-trip"
                value={t.id}
                checked={t.id === tripId}
                aria-label={'Elegir salida de las ' + clock(t.departure)}
                onChange={() => onSelect(t.id)}
              />
              <span className="ev-dep__time">
                {clock(t.departure)} <s>→</s> {clock(t.arrival)}
              </span>
              <span className="ev-dep__meta">
                Bus {t.bus} · {duration(t.departure, t.arrival)}
              </span>
              <span className="ev-dep__foot">
                <strong>{money(t.price)}</strong>
                <em>{t.available ?? 0} libres</em>
              </span>
              {t.price === cheapest && trips.length > 1 && (
                <span className="ev-dep__tag">Más económico</span>
              )}
            </label>
          ))}
        </div>
      )}
    </section>
  )
}

/* ---------- Tarjeta del viaje (izquierda) ---------- */

function TripCard({
  trip,
  query,
  selectedSeats,
  total,
}: {
  trip?: Trip
  query: SearchQuery
  selectedSeats: Seat[]
  total: number
}) {
  return (
    <aside className="ev-card ev-up ev-d1" aria-label="Resumen de tu viaje">
      <div className="ev-photo" aria-hidden="true">
        <img src="/auth-background-hd.png" alt="" />
      </div>

      <h2>
        {trip?.origin ?? query.origin}
        <ArrowRight size={22} aria-hidden="true" />
        {trip?.destination ?? query.destination}
      </h2>

      <p className="ev-when">
        <CalendarDays size={18} aria-hidden="true" />
        {trip ? dateLabel(trip.departure) : '—'}
        <i aria-hidden="true">·</i>
        {trip ? clock(trip.departure) : '—'}
      </p>

      <div className="ev-picked" aria-live="polite">
        <small>Sillas elegidas</small>
        {selectedSeats.length ? (
          <span>
            {selectedSeats.map((s) => (
              <b key={s.id}>{s.number}</b>
            ))}
          </span>
        ) : (
          <em>Aún no has elegido una silla.</em>
        )}
      </div>

      <div className="ev-total">
        <small>Total a pagar</small>
        <strong key={total}>
          {money(total)} <span>COP</span>
        </strong>
      </div>
    </aside>
  )
}

/* ---------- Mapa de sillas (centro) ---------- */

function SeatMap({
  trip,
  seats,
  selected,
  loading,
  onToggle,
}: {
  trip?: Trip
  seats: Seat[]
  selected: number[]
  loading: boolean
  onToggle: (seat: Seat) => void
}) {
  const rows = groupInRows(seats)

  const renderSeat = (s: Seat, rowIndex: number) => {
    const isSelected = s.id !== undefined && selected.includes(s.id)
    const unavailable = s.state !== 'Libre'
    const kind = seatKind(rowIndex, s)

    const className =
      `ev-seat ev-${kind}` +
      (unavailable ? ' ev-occ' : '') +
      (isSelected ? ' ev-sel' : '')

    const label =
      `Silla ${s.number}, ${KIND_LABEL[kind]}, ` +
      (unavailable
        ? s.state.toLowerCase()
        : isSelected
          ? 'seleccionada'
          : 'libre') +
      (trip ? ', ' + money(trip.price + s.surcharge) : '')

    return (
      <button
        key={s.id ?? s.number}
        type="button"
        className={className}
        disabled={unavailable}
        aria-pressed={isSelected}
        aria-label={label}
        onClick={() => onToggle(s)}
      >
        {kind === 'acc' && <Accessibility size={22} aria-hidden="true" />}
        {kind === 'vip' && <Star size={20} fill="currentColor" aria-hidden="true" />}
        <span>{s.number}</span>
      </button>
    )
  }

  const pickedAccessible = rows.some((row, i) =>
    row.some((s) => i === 0 && s.id !== undefined && selected.includes(s.id)),
  )

  return (
    <section className="ev-map ev-up ev-d2" aria-label="Mapa de sillas">
      <ul className="ev-legend">
        <li><Accessibility size={18} aria-hidden="true" /> Discapacitados</li>
        <li><i className="ev-dot ev-dot--vip"><Star size={11} fill="currentColor" aria-hidden="true" /></i> VIP</li>
        <li><i className="ev-dot" /> Normal</li>
        <li><i className="ev-dot ev-dot--sel" /> Tu silla</li>
        <li><i className="ev-dot ev-dot--occ" /> No disponible</li>
      </ul>

      <div className="ev-deck">
        {!trip ? (
          <p className="ev-empty">Elige una salida para ver las sillas.</p>
        ) : loading && !seats.length ? (
          <p className="ev-empty" role="status">
            Consultando disponibilidad…
          </p>
        ) : (
          rows.map((row, i) => (
            <div className="ev-row" key={i}>
              <span className="ev-rn" aria-hidden="true">
                {i + 1}
              </span>

              {row.slice(0, 2).map((s) => renderSeat(s, i))}

              <span className="ev-aisle" aria-hidden="true">
                {i === 2 && <ChevronsUp size={26} />}
              </span>

              {row.slice(2).map((s) => renderSeat(s, i))}
            </div>
          ))
        )}
      </div>

      {pickedAccessible && (
        <p className="ev-msg ev-msg--info" role="status">
          La fila 1 es de uso exclusivo para personas con discapacidad.
        </p>
      )}
    </section>
  )
}

/* ---------- Información y acciones (derecha) ---------- */

function InfoPanel({
  selectedCount,
  busy,
  onContinue,
  onCancel,
}: {
  selectedCount: number
  busy: boolean
  onContinue: () => void
  onCancel: () => void
}) {
  return (
    <aside className="ev-side ev-up ev-d3">
      <div className="ev-info">
        <h2>
          <Info size={22} aria-hidden="true" />
          Información importante
        </h2>

        <ul>
          <li>
            <Accessibility size={22} aria-hidden="true" />
            <span>
              <b>Fila 1:</b> personas con discapacidad
            </span>
          </li>
          <li className="ev-vip-i">
            <Star size={20} fill="currentColor" aria-hidden="true" />
            <span>
              <b>Fila 2:</b> servicio VIP
            </span>
          </li>
          <li>
            <Armchair size={22} aria-hidden="true" />
            <span>
              <b>Resto de filas:</b> servicio normal
            </span>
          </li>
        </ul>

        <p>
          Hasta {MAX_SEATS} sillas por compra. Tu reserva se mantiene 10 minutos
          mientras pagas.
        </p>
      </div>

      <button
        type="button"
        className="ev-btn-red ev-cta"
        disabled={!selectedCount || busy}
        onClick={onContinue}
      >
        {selectedCount ? 'Continuar' : 'Elige una silla'}
        <ArrowRight size={22} aria-hidden="true" />
      </button>

      <button
        type="button"
        className="ev-cancel"
        disabled={!selectedCount || busy}
        onClick={onCancel}
      >
        Cancelar reserva
      </button>
    </aside>
  )
}

/* ---------- Ventana: datos de los pasajeros ---------- */

function PassengerDialog({
  dialogRef,
  trip,
  seats,
  total,
  busy,
  error,
  onSubmit,
  onClose,
}: {
  dialogRef: RefObject<HTMLDialogElement>
  trip?: Trip
  seats: Seat[]
  total: number
  busy: boolean
  error: string
  onSubmit: (e: FormEvent<HTMLFormElement>) => void
  onClose: () => void
}) {
  return (
    <dialog ref={dialogRef} aria-labelledby="ev-dlgT" onCancel={onClose}>
      <form onSubmit={onSubmit}>
        <h3 id="ev-dlgT">Datos de los pasajeros</h3>

        {trip && (
          <p style={{ fontSize: 14, color: 'var(--muted)' }}>
            {trip.origin} → {trip.destination} · {dateLabel(trip.departure)} ·{' '}
            {clock(trip.departure)}
          </p>
        )}

        <div className="ev-pax">
          {seats.map((s) => (
            <fieldset key={s.id}>
              <legend>
                Silla {s.number}
                {s.premium ? ' · Premium' : ''}
              </legend>

              <label>
                Nombre completo
                <input
                  name={'nombre' + s.id}
                  required
                  minLength={3}
                  autoComplete="off"
                />
              </label>

              <label>
                Documento
                <input
                  name={'documento' + s.id}
                  required
                  minLength={5}
                  inputMode="numeric"
                  autoComplete="off"
                />
              </label>
            </fieldset>
          ))}
        </div>

        <p className="ev-dlgtotal">
          Total: <strong>{money(total)} COP</strong>
        </p>

        {error && (
          <p className="ev-msg ev-msg--bad" role="alert">
            {error}
          </p>
        )}

        <div className="ev-acts">
          <button
            type="button"
            className="ev-btn-ghost"
            disabled={busy}
            onClick={onClose}
          >
            Cambiar sillas
          </button>

          <button type="submit" className="ev-btn-red" disabled={busy}>
            {busy ? 'Reservando…' : 'Reservar'}
          </button>
        </div>
      </form>
    </dialog>
  )
}

/* ---------- Pantalla completa (estado y llamadas a la API) ---------- */

function EligeViaje({
  token,
  onPurchased,
}: {
  token: Token
  onPurchased: () => void
}) {
  /* Búsqueda */
  const [form, setForm] = useState<SearchQuery>({
    origin: 'Cúcuta',
    destination: 'Pamplona',
    date: day(),
  })
  const [query, setQuery] = useState<SearchQuery>(form)

  /* Datos del backend */
  const [trips, setTrips] = useState<Trip[]>([])
  const [tripId, setTripId] = useState('')
  const [seats, setSeats] = useState<Seat[]>([])
  const [selected, setSelected] = useState<number[]>([])

  /* Estado de la interfaz */
  const [loadingTrips, setLoadingTrips] = useState(true)
  const [loadingSeats, setLoadingSeats] = useState(false)
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [done, setDone] = useState('')
  const [step, setStep] = useState<1 | 2 | 3>(1)
  const [attempt, setAttempt] = useState(0)
  const [busy, setBusy] = useState(false)

  const dialog = useRef<HTMLDialogElement>(null)
  const lock = useRef(false)

  /* ----- Consultar las salidas de la ruta y la fecha ----- */
  useEffect(() => {
    let active = true

    setLoadingTrips(true)
    setError('')

    travelApi
      .search(query)
      .then((list) => {
        if (!active) return

        const sorted = [...list].sort((a, b) => a.departure - b.departure)

        setTrips(sorted)
        setTripId(sorted[0]?.id ?? '')
        setSelected([])
      })
      .catch((e) => {
        if (!active) return

        setTrips([])
        setTripId('')
        setError((e as Error).message)
      })
      .finally(() => {
        if (active) setLoadingTrips(false)
      })

    return () => {
      active = false
    }
  }, [query])

  /* ----- Consultar las sillas del viaje elegido ----- */
  useEffect(() => {
    if (!tripId) {
      setSeats([])
      return
    }

    let active = true

    setLoadingSeats(true)

    travelApi
      .seats(tripId)
      .then((list) => {
        if (!active) return

        const sorted = [...list].sort((a, b) => a.number - b.number)

        setSeats(sorted)

        // Quita las sillas elegidas que ya no estén libres
        setSelected((old) =>
          old.filter((id) =>
            sorted.some((s) => s.id === id && s.state === 'Libre'),
          ),
        )
      })
      .catch((e) => {
        if (active) setError((e as Error).message)
      })
      .finally(() => {
        if (active) setLoadingSeats(false)
      })

    return () => {
      active = false
    }
  }, [tripId, attempt])

  /* ----- Valores derivados ----- */
  const trip = trips.find((t) => t.id === tripId)

  const selectedSeats = seats.filter(
    (s) => s.id !== undefined && selected.includes(s.id),
  )

  const total = trip
    ? selectedSeats.reduce((sum, s) => sum + trip.price + s.surcharge, 0)
    : 0

  /* ----- Acciones ----- */

  function handleSearch(e: FormEvent) {
    e.preventDefault()

    if (normalize(form.origin) === normalize(form.destination)) {
      setFormError('El origen y el destino deben ser diferentes.')
      return
    }

    setFormError('')
    setDone('')
    setStep(1)
    setQuery({ ...form })
  }

  function handleSelectTrip(id: string) {
    setTripId(id)
    setSelected([])
    setDone('')
    setStep(1)
  }

  function handleToggleSeat(seat: Seat) {
    const id = seat.id

    if (id === undefined || seat.state !== 'Libre' || busy) return

    setDone('')
    setStep(1)

    setSelected((old) => {
      if (old.includes(id)) return old.filter((x) => x !== id)
      if (old.length < MAX_SEATS) return [...old, id]
      return old
    })
  }

  function handleCancelSelection() {
    setSelected([])
    setDone('')
    setStep(1)
  }

  function openDialog() {
    if (!selectedSeats.length) return

    setFormError('')
    setStep(2)

    const d = dialog.current
    if (!d) return

    if (typeof d.showModal === 'function') d.showModal()
    else d.setAttribute('open', '')
  }

  function closeDialog() {
    dialog.current?.close()
    setStep(1)
  }

  /** Crea la compra (reserva) en el backend. */
  async function handleReserve(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()

    if (lock.current || !trip || !selectedSeats.length) return

    lock.current = true
    setBusy(true)
    setFormError('')

    const values = new FormData(e.currentTarget)

    try {
      await apiRequest('/venta/compras', token, 'POST', {
        id_viaje: Number(trip.id),
        pasajeros: selectedSeats.map((s) => ({
          id_silla: s.id,
          nombre: values.get('nombre' + s.id),
          documento: values.get('documento' + s.id),
        })),
      })

      dialog.current?.close()
      setSelected([])
      setStep(3)
      setDone(
        'Reserva creada. Tienes 10 minutos para pagarla en tu historial, más abajo.',
      )
      setAttempt((n) => n + 1)
      onPurchased()

      // Lleva al cliente al historial para que pague
      window.setTimeout(() => {
        document
          .getElementById('mc-historial')
          ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }, 400)
    } catch (ex) {
      setFormError((ex as Error).message)
      setAttempt((n) => n + 1)
    } finally {
      lock.current = false
      setBusy(false)
    }
  }

  /* ----- Pantalla ----- */
  const stage: 1 | 2 | 3 = !trip ? 1 : step === 1 ? 2 : 3

  return (
    <div className="ev">
      <div className="ev-page">
        <div className="ev-bg" aria-hidden="true">
          <img src="/auth-background-hd.png" alt="" />
        </div>
        <div className="ev-bgveil" aria-hidden="true" />

        <div className="ev-wrap">
          <Hero />

          <RouteSearch
            form={form}
            onChange={setForm}
            onSubmit={handleSearch}
            loading={loadingTrips}
            error={formError}
          />

          <section className="ev-glass ev-board ev-up ev-d3">
            <Stepper stage={stage} />

            {done && (
              <p className="ev-msg ev-msg--ok" role="status">
                {done}
              </p>
            )}

            {error && (
              <p className="ev-msg ev-msg--bad" role="alert">
                {error}
              </p>
            )}

            <TripPicker
              trips={trips}
              query={query}
              tripId={tripId}
              loading={loadingTrips}
              onSelect={handleSelectTrip}
            />

            <div className="ev-cols">
              <TripCard
                trip={trip}
                query={query}
                selectedSeats={selectedSeats}
                total={total}
              />

              <SeatMap
                trip={trip}
                seats={seats}
                selected={selected}
                loading={loadingSeats}
                onToggle={handleToggleSeat}
              />

              <InfoPanel
                selectedCount={selectedSeats.length}
                busy={busy}
                onContinue={openDialog}
                onCancel={handleCancelSelection}
              />
            </div>
          </section>
        </div>
      </div>

      <PassengerDialog
        dialogRef={dialog}
        trip={trip}
        seats={selectedSeats}
        total={total}
        busy={busy}
        error={formError}
        onSubmit={handleReserve}
        onClose={closeDialog}
      />
    </div>
  )
}

/* =============================================================================
   PARTE 2 · HISTORIAL DE COMPRAS
   ============================================================================= */

/* ---------- Pago de una reserva pendiente ---------- */

function PendingPayment({
  order,
  remaining,
  busy,
  onPay,
  onAbandon,
}: {
  order: Order
  remaining: number
  busy: boolean
  onPay: (path: string, body: unknown) => void
  onAbandon: () => void
}) {
  const pending = order.pagos.find((p) => p.estado === 'PENDIENTE')

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()

    const values = new FormData(e.currentTarget)

    onPay(
      pending
        ? '/venta/pagos/' + pending.id_pago + '/simular-resultado'
        : '/venta/compras/' + order.id_compra + '/pagos',
      {
        ...(!pending && { metodo: values.get('metodo') }),
        resultado_simulado: values.get('resultado'),
      },
    )
  }

  const minutes = Math.floor(remaining / 60)
  const seconds = String(remaining % 60).padStart(2, '0')

  return (
    <form className="mc-pay" onSubmit={handleSubmit}>
      <p>
        Pago de demostración · Reserva válida por{' '}
        <strong>
          {minutes}:{seconds}
        </strong>
      </p>

      <label>
        Método de pago
        <select
          name="metodo"
          disabled={!!pending || busy}
          defaultValue={pending?.metodo || 'TARJETA'}
        >
          <option>TARJETA</option>
          <option>PSE</option>
        </select>
      </label>

      <label>
        Resultado simulado
        <select name="resultado" disabled={busy}>
          <option>APROBADO</option>
          <option>RECHAZADO</option>
          {!pending && <option>PENDIENTE</option>}
        </select>
      </label>

      <div className="mc-pay__row">
        <button type="submit" className="mc-btn" disabled={busy}>
          <CreditCard size={18} />
          {busy
            ? 'Procesando…'
            : pending
              ? 'Resolver pago pendiente'
              : 'Simular pago'}
        </button>

        <button
          type="button"
          className="mc-btn mc-btn--ghost"
          disabled={busy}
          onClick={onAbandon}
        >
          <XCircle size={18} />
          Abandonar reserva
        </button>
      </div>
    </form>
  )
}

/* ---------- Un tiquete con su cancelación ---------- */

function TicketRow({
  ticket,
  now,
  busy,
  quote,
  onAskRefund,
  onConfirmCancel,
  onCloseQuote,
}: {
  ticket: Ticket
  now: number
  busy: boolean
  quote: RefundQuote | null
  onAskRefund: () => void
  onConfirmCancel: () => void
  onCloseQuote: () => void
}) {
  const canCancel =
    ticket.estado === 'ACTIVO' && toTimestamp(ticket.salida) > now

  const isQuoting = quote?.id === ticket.id_tiquete

  return (
    <div className="mc-ticket">
      <div className="mc-ticket__info">
        <div className="mc-ticket__head">
          <span className="mc-ticket__name">{ticket.nombre_pasajero}</span>
          <span className={badgeClass(ticket.estado)}>{ticket.estado}</span>
        </div>

        <div className="mc-ticket__chips">
          <span>Silla {ticket.numero_silla}</span>

          {ticket.clase_pasaje && (
            <span>{ticket.clase_pasaje === 'PREMIUM' ? 'Premium' : 'Normal'}</span>
          )}

          <span>{money(ticket.valor)}</span>
          <span>{ticket.codigo}</span>
        </div>

      </div>

      {canCancel &&
        (isQuoting && quote ? (
          <div className="mc-ticket__refund">
            <p>
              Reembolso del {quote.porcentaje_reembolso}% ·{' '}
              {money(quote.monto_reembolso)}
            </p>

            <div className="mc-pay__row">
              <button
                type="button"
                className="mc-btn"
                disabled={busy}
                onClick={onConfirmCancel}
              >
                {busy ? 'Procesando…' : 'Confirmar cancelación'}
              </button>

              <button
                type="button"
                className="mc-btn mc-btn--ghost"
                disabled={busy}
                onClick={onCloseQuote}
              >
                <ArrowLeft size={16} />
                Volver
              </button>
            </div>
          </div>
        ) : (
          <button
            type="button"
            className="mc-btn mc-btn--ghost"
            disabled={busy}
            onClick={onAskRefund}
          >
            <XCircle size={17} />
            Cancelar tiquete
          </button>
        ))}
    </div>
  )
}

/* ---------- Tarjeta de una compra ---------- */

function OrderCard({
  order,
  now,
  busy,
  quote,
  onAction,
  onAskRefund,
  onCloseQuote,
}: {
  order: Order
  now: number
  busy: boolean
  quote: RefundQuote | null
  onAction: (path: string, body?: unknown) => void
  onAskRefund: (ticketId: number) => void
  onCloseQuote: () => void
}) {
  const first = order.tiquetes[0]

  const remaining = Math.max(
    0,
    Math.ceil((toTimestamp(order.fecha_expiracion) - now) / 1000),
  )

  const state =
    order.estado === 'PENDIENTE' && !remaining ? 'EXPIRADA' : order.estado

  return (
    <article className={'mc-order ' + orderTone(state)}>
      <div className="mc-order__top">
        <div>
          <h3 className="mc-order__route">
            {first
              ? `${first.origen} → ${first.destino}`
              : `Compra ${order.id_compra}`}
          </h3>

          <p className="mc-order__meta">
            <span className={badgeClass(state)}>{state}</span>
            Compra {order.id_compra}

            {first && (
              <>
                {' · '}
                {dateLabel(toTimestamp(first.salida))}
                {' · '}
                {clock(toTimestamp(first.salida))}
              </>
            )}
          </p>
        </div>

        <div className="mc-order__total">{money(order.total)}</div>
      </div>

      {order.estado === 'PENDIENTE' && remaining > 0 && (
        <PendingPayment
          order={order}
          remaining={remaining}
          busy={busy}
          onPay={onAction}
          onAbandon={() => {
            if (window.confirm('¿Deseas abandonar esta reserva?')) {
              onAction('/venta/compras/' + order.id_compra + '/abandonar')
            }
          }}
        />
      )}

      {order.tiquetes.map((ticket) => (
        <TicketRow
          key={ticket.id_tiquete}
          ticket={ticket}
          now={now}
          busy={busy}
          quote={quote}
          onAskRefund={() => onAskRefund(ticket.id_tiquete)}
          onConfirmCancel={() =>
            onAction('/venta/tiquetes/' + ticket.id_tiquete + '/cancelar')
          }
          onCloseQuote={onCloseQuote}
        />
      ))}
    </article>
  )
}

/* ---------- Paginación ---------- */

function Pagination({
  page,
  count,
  disabled,
  onPrevious,
  onNext,
}: {
  page: number
  count: number
  disabled: boolean
  onPrevious: () => void
  onNext: () => void
}) {
  if (page === 1 && count < PAGE_SIZE) return null

  return (
    <div className="mc__pager">
      <button
        type="button"
        className="mc-btn mc-btn--ghost"
        disabled={page === 1 || disabled}
        onClick={onPrevious}
      >
        <ChevronLeft size={18} />
        Anterior
      </button>

      <span>Página {page}</span>

      <button
        type="button"
        className="mc-btn mc-btn--ghost"
        disabled={count < PAGE_SIZE || disabled}
        onClick={onNext}
      >
        Siguiente
        <ChevronRight size={18} />
      </button>
    </div>
  )
}

/* =============================================================================
   COMPONENTE PRINCIPAL
   ============================================================================= */

export function MisCompras({
  token,
  selected,
}: {
  token: Token
  selected: boolean
}) {
  const [orders, setOrders] = useState<Order[]>([])
  const [page, setPage] = useState(1)
  const [reload, setReload] = useState(0)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [now, setNow] = useState(Date.now)
  const [quote, setQuote] = useState<RefundQuote | null>(null)

  const lock = useRef(false)

  /* ----- Consultar las compras del cliente ----- */
  useEffect(() => {
    let active = true

    setLoading(true)

    apiRequest<Order[]>(
      `/venta/mis-compras?size=${PAGE_SIZE}&page=${page}`,
      token,
    )
      .then((list) => {
        if (!active) return

        setOrders(list)
        setNow(Date.now())
      })
      .catch((e) => {
        if (active) setError(e.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [token, page, reload])

  /* ----- Temporizador de las reservas pendientes ----- */
  useEffect(() => {
    if (!orders.some((o) => o.estado === 'PENDIENTE')) return

    const timer = setInterval(() => setNow(Date.now()), 1000)

    return () => clearInterval(timer)
  }, [orders])

  /* ----- Acciones sobre compras y tiquetes ----- */

  /** Ejecuta una operación POST (pagar, abandonar, cancelar) y recarga. */
  async function runAction(path: string, body?: unknown) {
    if (lock.current) return

    lock.current = true
    setBusy(true)
    setError('')

    try {
      await apiRequest(path, token, 'POST', body)
      setQuote(null)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setReload((n) => n + 1)
      setBusy(false)
      lock.current = false
    }
  }

  /** Consulta cuánto se reembolsaría al cancelar un tiquete. */
  async function askRefund(ticketId: number) {
    setError('')

    try {
      const result = await apiRequest<Omit<RefundQuote, 'id'>>(
        '/venta/tiquetes/' + ticketId + '/reembolso-estimado',
        token,
      )

      setQuote({ id: ticketId, ...result })
    } catch (e) {
      setError((e as Error).message)
    }
  }

  function changePage(delta: number) {
    setQuote(null)
    setError('')
    setPage((p) => p + delta)
  }

  /* ----- Pantalla ----- */
  return (
    <main className="mc">
      {/* Parte 1: elegir viaje y sillas */}
      <EligeViaje
        token={token}
        onPurchased={() => {
          setPage(1)
          setReload((n) => n + 1)
        }}
      />

      {/* Parte 2: historial de compras */}
      <div className="mc__inner">
        <section className="glass mc__panel" aria-labelledby="mc-historial">
          <div className="mc__head">
            <div>
              <div className="mc__kicker">
                <i />
                Tus compras
              </div>

              <h2 className="mc__title" id="mc-historial">
                Historial de viajes
              </h2>
            </div>

            <div className="mc__actions">
              <button
                type="button"
                className="mc-btn"
                disabled={busy}
                onClick={() => go('inicio')}
              >
                <Search size={18} />
                Buscar otro viaje
              </button>

              {selected && (
                <button
                  type="button"
                  className="mc-btn mc-btn--ghost"
                  disabled={busy}
                  onClick={() => go('comprar')}
                >
                  <ArrowLeft size={18} />
                  Volver al viaje seleccionado
                </button>
              )}
            </div>
          </div>

          {error && (
            <div className="mc__notice" role="status">
              <CircleAlert size={18} />
              <span>{error}</span>
            </div>
          )}

          {loading ? (
            <p className="mc__loading" role="status">
              Cargando compras…
            </p>
          ) : !orders.length ? (
            <div className="mc__empty">
              <TicketIcon size={28} />
              <h3>Sin compras en esta página</h3>
              <p>Las reservas y los tiquetes aparecerán aquí.</p>
            </div>
          ) : (
            <div className="mc__list">
              {orders.map((order) => (
                <OrderCard
                  key={order.id_compra}
                  order={order}
                  now={now}
                  busy={busy}
                  quote={quote}
                  onAction={(path, body) => void runAction(path, body)}
                  onAskRefund={(id) => void askRefund(id)}
                  onCloseQuote={() => setQuote(null)}
                />
              ))}
            </div>
          )}

          <Pagination
            page={page}
            count={orders.length}
            disabled={loading || busy}
            onPrevious={() => changePage(-1)}
            onNext={() => changePage(1)}
          />
        </section>
      </div>
    </main>
  )
}