/* =============================================================================
   PURCHASE FLOW · único proceso de compra de tiquetes
   -----------------------------------------------------------------------------
   Pasos: 1) buscar y elegir salida · 2) elegir sillas · 3) datos de los
   pasajeros y reserva. Lo usan la ruta "comprar" y la pantalla "Mis compras",
   así que hay UNA sola implementación de las reglas:

   - Reglas de pasajeros, categorías y pasos: ../utils/purchase.ts
   - Categorías y recargos de las sillas: las entrega el backend (no se
     definen aquí). Ciudades sugeridas: /programacion/rutas (useCities).
   - La disponibilidad se vuelve a pedir al backend al cambiar de viaje, al
     liberar o reservar sillas y al volver a la pestaña.

   Estilos: ./PurchaseFlow.css (prefijo .ev-)
   ============================================================================= */

import { useEffect, useRef, useState, type FormEvent, type RefObject } from 'react'

import {
  ArrowRight,
  Armchair,
  CalendarDays,
  Check,
  CheckCircle2,
  ChevronsUp,
  CreditCard,
  Download,
  Landmark,
  Info,
  MapPin,
  Smartphone,
  Star,
} from 'lucide-react'

import { useCities } from '../hooks/useCities'
import { TripSearchForm } from './TripSearchForm'
import { apiRequest, downloadPurchaseReceipt, travelApi, type Token } from '../services/api'
import type { Seat, Trip } from '../types/travel'
import { clock, dateLabel, day, duration, money } from '../utils/format'
import { apiErrorMessage } from '../utils/errors'
import {
  DOCUMENT_MAX,
  MAX_SEATS,
  NAME_MAX,
  categoryLabel,
  cleanPassenger,
  isPreferential,
  keepAvailable,
  purchaseProgress,
  seatCategories,
  seatPrice,
  toggleSeatId,
  validatePassenger,
  type SeatCategory,
} from '../utils/purchase'

import authBackground from '../assets/images/auth-background-hd.webp'
import authBackground768 from '../assets/images/auth-background-hd-768.webp'
import authBackground1200 from '../assets/images/auth-background-hd-1200.webp'
import './PurchaseFlow.css'

type SeatKind = 'vip' | 'std'

type SearchQuery = {
  origin: string
  destination: string
  date: string
}

/** Normaliza un texto para comparar ciudades (sin tildes ni mayúsculas). */
const normalize = (value: string) =>
  value
    .trim()
    .toLocaleLowerCase('es')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')

/** Agrupa las sillas en filas de 4 (2 + pasillo + 2). */
function groupInRows(seats: Seat[]) {
  const rows: Seat[][] = []

  for (let i = 0; i < seats.length; i += 4) {
    rows.push(seats.slice(i, i + 4))
  }

  return rows
}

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
/* ---------- Buscador de ruta ---------- */

/* Es el mismo buscador de «Buscar viajes»: ver TripSearchForm. */
function RouteSearch(props: {
  form: SearchQuery
  onChange: (form: SearchQuery) => void
  onSubmit: (e: FormEvent) => void
  loading: boolean
  error: string
  cities: string[]
}) {
  return (
    <div className="ev-glass ev-search ev-up ev-d2">
      <TripSearchForm {...props} />
    </div>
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
              {t.price === cheapest && trips.some((o) => o.price > cheapest) && (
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
        <img
            src={authBackground}
            srcSet={`${authBackground768} 768w, ${authBackground1200} 1200w, ${authBackground} 1672w`}
            sizes="100vw"
            alt=""
            loading="lazy"
            decoding="async"
          />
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
  ready,
  onToggle,
}: {
  trip?: Trip
  seats: Seat[]
  selected: number[]
  loading: boolean
  ready: boolean
  onToggle: (seat: Seat) => void
}) {
  const rows = groupInRows(seats)
  const categories = seatCategories(seats)

  const renderSeat = (s: Seat) => {
    const isSelected = s.id !== undefined && selected.includes(s.id)
    const unavailable = s.state !== 'Libre'
    const kind: SeatKind = isPreferential(s) ? 'vip' : 'std'

    const className =
      `ev-seat ev-${kind}` +
      (unavailable ? ' ev-occ' : '') +
      (isSelected ? ' ev-sel' : '')

    const label =
      `Silla ${s.number}, ${categoryLabel(s.category)}, ` +
      (unavailable
        ? s.state.toLowerCase()
        : isSelected
          ? 'seleccionada'
          : 'libre') +
      (trip ? ', ' + money(seatPrice(trip, s)) : '')

    return (
      <button
        key={s.id ?? s.number}
        type="button"
        className={className}
        disabled={unavailable || !ready}
        title={trip ? money(seatPrice(trip, s)) : undefined}
        aria-pressed={isSelected}
        aria-label={label}
        onClick={() => onToggle(s)}
      >
        {kind === 'vip' && <Star size={20} fill="currentColor" aria-hidden="true" />}
        <span>{s.number}</span>
      </button>
    )
  }

  return (
    <section className="ev-map ev-up ev-d2" aria-label="Mapa de sillas">
      <ul className="ev-legend">
        {categories.map((c) =>
          c.key === 'PREFERENCIAL' ? (
            <li key={c.key}><i className="ev-dot ev-dot--vip"><Star size={11} fill="currentColor" aria-hidden="true" /></i> {c.label}{c.surcharge > 0 && ' (con recargo)'}</li>
          ) : (
            <li key={c.key}><i className="ev-dot" /> {c.label}</li>
          ),
        )}
        <li><i className="ev-dot ev-dot--sel" /> Tu silla</li>
        <li><i className="ev-dot ev-dot--occ" /> Reservada u ocupada</li>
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

              {row.slice(0, 2).map((s) => renderSeat(s))}

              <span className="ev-aisle" aria-hidden="true">
                {i === 2 && <ChevronsUp size={26} />}
              </span>

              {row.slice(2).map((s) => renderSeat(s))}
            </div>
          ))
        )}
      </div>

    </section>
  )
}

/* ---------- Información y acciones (derecha) ---------- */

function InfoPanel({
  categories,
  loggedIn,
  selectedCount,
  busy,
  onContinue,
  onCancel,
}: {
  categories: SeatCategory[]
  loggedIn: boolean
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
          {categories.length === 0 && (
            <li>
              <Armchair size={22} aria-hidden="true" />
              <span>Las categorías de silla se muestran al elegir una salida.</span>
            </li>
          )}
          {categories.map((c) =>
            c.key === 'PREFERENCIAL' ? (
              <li key={c.key} className="ev-vip-i">
                <Star size={20} fill="currentColor" aria-hidden="true" />
                <span>
                  <b>{c.label}:</b> {c.surcharge > 0 ? 'con recargo, ya incluido en el total' : 'sin recargo'}
                </span>
              </li>
            ) : (
              <li key={c.key}>
                <Armchair size={22} aria-hidden="true" />
                <span>
                  <b>{c.label}:</b> {c.surcharge > 0 ? 'con recargo, ya incluido en el total' : 'sin recargo'}
                </span>
              </li>
            ),
          )}
        </ul>

        <p>
          Hasta {MAX_SEATS} sillas por compra. Tu reserva se mantiene 10 minutos
          mientras pagas.
        </p>
      </div>

      {loggedIn ? (
        <button
          type="button"
          className="ev-btn-red ev-cta"
          disabled={!selectedCount || busy}
          onClick={onContinue}
        >
          {selectedCount ? 'Continuar al pago' : 'Elige una silla'}
          <ArrowRight size={22} aria-hidden="true" />
        </button>
      ) : (
        <a className="ev-btn-red ev-cta" href="#ingresar">
          Iniciar sesión para reservar
          <ArrowRight size={22} aria-hidden="true" />
        </a>
      )}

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
      <form onSubmit={onSubmit} noValidate>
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
                {isPreferential(s) ? ' · ' + categoryLabel(s.category) : ''}
              </legend>

              <label>
                Nombre completo
                <input
                  name={'nombre' + s.id}
                  placeholder="Nombre y apellido"
                  required
                  maxLength={NAME_MAX}
                  autoComplete="off"
                />
              </label>

              <label>
                Documento
                <input
                  name={'documento' + s.id}
                  placeholder="Número de documento"
                  required
                  inputMode="numeric"
                  maxLength={DOCUMENT_MAX}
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


/* ---------- Ventana: pago inmediato de la reserva ---------- */

type PaymentMethod = 'PSE' | 'NEQUI' | 'TARJETA'

type ReservedPurchase = {
  id: number
  trip: Trip
  seats: Seat[]
  total: number
}

function PaymentDialog({
  dialogRef,
  purchase,
  busy,
  error,
  success,
  onSubmit,
  onDownload,
  downloading,
  onClose,
}: {
  dialogRef: RefObject<HTMLDialogElement>
  purchase: ReservedPurchase | null
  busy: boolean
  error: string
  success: boolean
  downloading: boolean
  onSubmit: (e: FormEvent<HTMLFormElement>, method: PaymentMethod) => void
  onDownload: () => void
  onClose: () => void
}) {
  const [method, setMethod] = useState<PaymentMethod>('PSE')

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!e.currentTarget.reportValidity()) return
    onSubmit(e, method)
  }

  return (
    <dialog
      ref={dialogRef}
      className="ev-payment-dialog"
      aria-labelledby="ev-payment-title"
      onCancel={(event) => {
        if (busy) event.preventDefault()
        else onClose()
      }}
    >
      {success ? (
        <section className="ev-payment-success" role="status">
          <span className="ev-payment-success__icon"><CheckCircle2 size={34} /></span>
          <h3 id="ev-payment-title">¡Pago confirmado!</h3>
          <p>Tu compra quedó confirmada y tus tiquetes ya están activos.</p>
          {purchase && <strong>{money(purchase.total)} COP</strong>}
          {error && <p className="ev-msg ev-msg--bad" role="alert">{error}</p>}
          <button
            type="button"
            className="ev-btn-red ev-payment-download"
            disabled={downloading || !purchase}
            onClick={onDownload}
          >
            <Download size={18} aria-hidden="true" />
            {downloading ? 'Preparando tiquetes…' : purchase && purchase.seats.length > 1 ? 'Descargar tiquetes (PDF)' : 'Descargar tiquete (PDF)'}
          </button>
          <button type="button" className="ev-btn-ghost" onClick={onClose}>
            Finalizar
          </button>
        </section>
      ) : (
        <form onSubmit={handleSubmit} noValidate>
          <div className="ev-payment-heading">
            <span><CreditCard size={21} /></span>
            <div>
              <h3 id="ev-payment-title">Completa tu pago</h3>
              <p>Último paso para confirmar tus sillas.</p>
            </div>
          </div>

          {purchase && (
            <div className="ev-payment-summary">
              <div>
                <strong>{purchase.trip.origin} → {purchase.trip.destination}</strong>
                <small>{dateLabel(purchase.trip.departure)} · {clock(purchase.trip.departure)}</small>
              </div>
              <div className="ev-payment-summary__seats">
                {purchase.seats.map((seat) => <span key={seat.id}>Silla {seat.number}</span>)}
              </div>
              <div className="ev-payment-summary__total">
                <span>Total a pagar</span>
                <strong>{money(purchase.total)} COP</strong>
              </div>
            </div>
          )}

          <fieldset className="ev-payment-methods">
            <legend>Elige cómo quieres pagar</legend>
            <label className={method === 'PSE' ? 'is-selected' : ''}>
              <input type="radio" name="payment-method" value="PSE" checked={method === 'PSE'} onChange={() => setMethod('PSE')} />
              <Landmark size={19} aria-hidden="true" />
              <span><b>PSE</b><small>Débito desde tu banco</small></span>
            </label>
            <label className={method === 'NEQUI' ? 'is-selected' : ''}>
              <input type="radio" name="payment-method" value="NEQUI" checked={method === 'NEQUI'} onChange={() => setMethod('NEQUI')} />
              <Smartphone size={19} aria-hidden="true" />
              <span><b>Nequi</b><small>Pago desde tu celular</small></span>
            </label>
            <label className={method === 'TARJETA' ? 'is-selected' : ''}>
              <input type="radio" name="payment-method" value="TARJETA" checked={method === 'TARJETA'} onChange={() => setMethod('TARJETA')} />
              <CreditCard size={19} aria-hidden="true" />
              <span><b>Tarjeta</b><small>Simulación de pago</small></span>
            </label>
          </fieldset>

          {method === 'PSE' && (
            <div className="ev-payment-fields">
              <label>
                Banco
                <select name="banco" required defaultValue="">
                  <option value="" disabled>Selecciona tu banco</option>
                  <option value="BANCOLOMBIA">Bancolombia</option>
                  <option value="DAVIVIENDA">Davivienda</option>
                  <option value="BANCO_BOGOTA">Banco de Bogotá</option>
                  <option value="BBVA">BBVA Colombia</option>
                  <option value="BANCO_CAJA_SOCIAL">Banco Caja Social</option>
                  <option value="BANCO_POPULAR">Banco Popular</option>
                  <option value="BANCO_OCCIDENTE">Banco de Occidente</option>
                  <option value="SCOTIABANK_COLPATRIA">Scotiabank Colpatria</option>
                  <option value="BANCO_AGRARIO">Banco Agrario</option>
                  <option value="BANCO_AV_VILLAS">Banco AV Villas</option>
                  <option value="NU">Nu Colombia</option>
                </select>
              </label>
              <div className="ev-payment-fields__grid">
                <label>
                  Tipo de persona
                  <select name="tipo_persona" defaultValue="NATURAL">
                    <option value="NATURAL">Natural</option>
                    <option value="JURIDICA">Jurídica</option>
                  </select>
                </label>
                <label>
                  Tipo de documento
                  <select name="tipo_documento" defaultValue="CC">
                    <option value="CC">Cédula</option>
                    <option value="CE">Cédula de extranjería</option>
                    <option value="NIT">NIT</option>
                    <option value="TI">Tarjeta de identidad</option>
                    <option value="PA">Pasaporte</option>
                  </select>
                </label>
              </div>
              <label>
                Número de documento
                <input name="documento_pse" required inputMode="numeric" maxLength={15} placeholder="Tu número de documento" />
              </label>
              <label>
                Correo electrónico
                <input name="correo_pse" type="email" required autoComplete="email" placeholder="correo@ejemplo.com" />
              </label>
              <p className="ev-payment-note">En una integración real, PSE te redirige al entorno seguro de tu banco. Esta versión solo simula la selección; no abre el portal ni solicita claves, PIN o números de cuenta.</p>
            </div>
          )}

          {method === 'NEQUI' && (
            <div className="ev-payment-fields">
              <label>
                Número de celular asociado a Nequi
                <input name="nequi_phone" type="tel" required inputMode="numeric" pattern="[0-9]{10}" minLength={10} maxLength={10} placeholder="Ej. 3001234567" />
              </label>
              <p className="ev-payment-note">Ingresa los 10 dígitos del celular asociado a tu Nequi. Nunca compartas tu clave ni códigos de seguridad.</p>
            </div>
          )}

          {method === 'TARJETA' && (
            <p className="ev-payment-note">La tarjeta está disponible únicamente como método de demostración. No ingreses números de tarjeta ni códigos de seguridad.</p>
          )}

          {error && <p className="ev-msg ev-msg--bad" role="alert">{error}</p>}

          <div className="ev-acts ev-payment-actions">
            <button type="button" className="ev-btn-ghost" disabled={busy} onClick={onClose}>Pagar más tarde</button>
            <button type="submit" className="ev-btn-red" disabled={busy || !purchase}>
              {busy ? 'Procesando pago…' : 'Pagar ahora'}
              <ArrowRight size={18} aria-hidden="true" />
            </button>
          </div>
          <p className="ev-payment-demo">Pago de demostración: el resultado lo determina el servidor; no se realiza un cobro bancario real.</p>
        </form>
      )}
    </dialog>
  )
}


/* ---------- Pantalla completa (estado y llamadas a la API) ---------- */

export function PurchaseFlow({
  token,
  initialTrip,
  onPurchased,
}: {
  /** Sin token la pantalla es de solo consulta (pide iniciar sesión para reservar). */
  token?: Token
  /** Viaje elegido antes (por ejemplo, desde el inicio). */
  initialTrip?: Trip
  onPurchased?: () => void
}) {
  /* Búsqueda */
  const [form, setForm] = useState<SearchQuery>(() =>
    initialTrip
      ? {
          origin: initialTrip.origin,
          destination: initialTrip.destination,
          date: day(initialTrip.departure),
        }
      : { origin: 'Cúcuta', destination: 'Pamplona', date: day() },
  )
  const [query, setQuery] = useState<SearchQuery>(form)
  const cities = useCities()

  /* Datos del backend */
  const [trips, setTrips] = useState<Trip[]>([])
  const [tripId, setTripId] = useState('')
  const [loadedSeats, setLoadedSeats] = useState<{ tripId: string; list: Seat[] }>({
    tripId: '',
    list: [],
  })
  const [selected, setSelected] = useState<number[]>([])

  /* Estado de la interfaz */
  const [loadingTrips, setLoadingTrips] = useState(true)
  const [loadingSeats, setLoadingSeats] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [formError, setFormError] = useState('')
  const [done, setDone] = useState('')
  const [confirming, setConfirming] = useState(false)
  const [paymentPurchase, setPaymentPurchase] = useState<ReservedPurchase | null>(null)
  const [paymentError, setPaymentError] = useState('')
  const [paymentSuccess, setPaymentSuccess] = useState(false)
  const [downloadingTicket, setDownloadingTicket] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [busy, setBusy] = useState(false)

  const dialog = useRef<HTMLDialogElement>(null)
  const paymentDialog = useRef<HTMLDialogElement>(null)
  const lock = useRef(false)
  const wantedTrip = useRef(initialTrip?.id ?? '')
  const keepTrip = useRef(false)
  const live = useRef({ tripId: '', selected: [] as number[], seats: [] as Seat[] })

  function closeDialog() {
    const d = dialog.current
    if (d?.open) d.close()
    setConfirming(false)
  }


  useEffect(() => {
    if (!paymentPurchase) return
    const current = paymentDialog.current
    if (!current || current.open) return
    if (typeof current.showModal === 'function') current.showModal()
    else current.setAttribute('open', '')
  }, [paymentPurchase])


  function closePaymentDialog() {
    const current = paymentDialog.current
    if (current?.open) current.close()
    setPaymentPurchase(null)
    setPaymentError('')
    setPaymentSuccess(false)
  }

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

        if (keepTrip.current && sorted.some((t) => t.id === live.current.tripId)) {
          // Compra recién hecha: se conserva el viaje y se refresca su disponibilidad
          keepTrip.current = false
          return
        }

        keepTrip.current = false

        // Viaje que llegó preseleccionado (solo la primera vez)
        const wanted = wantedTrip.current
        wantedTrip.current = ''

        setTripId(wanted && sorted.some((t) => t.id === wanted) ? wanted : '')
        setSelected([])
      })
      .catch((e) => {
        if (!active) return

        setTrips([])
        setTripId('')
        setSelected([])
        setError(apiErrorMessage(e, (e as Error).message))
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
      setLoadedSeats({ tripId: '', list: [] })
      return
    }

    let active = true

    setLoadingSeats(true)

    travelApi
      .seats(tripId)
      .then((list) => {
        if (!active) return

        const sorted = [...list].sort((a, b) => a.number - b.number)
        const before = live.current
        const mine = before.tripId === tripId ? before.selected : []
        const kept = keepAvailable(mine, sorted)
        const lost = mine.filter((id) => !kept.includes(id))

        setLoadedSeats({ tripId, list: sorted })
        setSelected(kept)

        // Otra persona tomó una silla mientras el cliente compraba
        if (lost.length) {
          const numbers = lost
            .map((id) => before.seats.find((s) => s.id === id)?.number ?? id)
            .join(', ')

          setNotice(
            (lost.length === 1
              ? `La silla ${numbers} ya no está disponible porque otra persona la tomó.`
              : `Las sillas ${numbers} ya no están disponibles porque otra persona las tomó.`) +
              ' Elige otra para continuar.',
          )
          closeDialog()
        }
      })
      .catch((e) => {
               if (active) setError(apiErrorMessage(e, (e as Error).message))
      })
      .finally(() => {
        if (active) setLoadingSeats(false)
      })

    return () => {
      active = false
    }
  }, [tripId, attempt])

  /* ----- Refrescar la disponibilidad al volver a esta pestaña ----- */
  useEffect(() => {
    const refresh = () => {
      if (document.visibilityState === 'visible') setAttempt((n) => n + 1)
    }

    document.addEventListener('visibilitychange', refresh)
    return () => document.removeEventListener('visibilitychange', refresh)
  }, [])

  /* ----- Valores derivados ----- */
  const trip = trips.find((t) => t.id === tripId)

  // Solo se usan las sillas del viaje elegido: nunca las del anterior
  const seats = loadedSeats.tripId === tripId ? loadedSeats.list : []
  const ready = Boolean(tripId) && loadedSeats.tripId === tripId && !loadingSeats

  const selectedSeats = seats.filter(
    (s) => s.id !== undefined && selected.includes(s.id),
  )

  const total = trip
    ? selectedSeats.reduce((sum, s) => sum + seatPrice(trip, s), 0)
    : 0

  live.current = { tripId, selected, seats }

  const stage = purchaseProgress({
    tripChosen: Boolean(trip),
    seatsLoaded: Boolean(trip) && loadedSeats.tripId === tripId,
    selectedCount: selectedSeats.length,
    confirming,
    reserved: Boolean(done),
  })

  /* ----- Acciones ----- */

  function handleSearch(e: FormEvent) {
    e.preventDefault()

    if (normalize(form.origin) === normalize(form.destination)) {
      setFormError('El origen y el destino deben ser diferentes.')
      return
    }

    closeDialog()
    setFormError('')
    setNotice('')
    setDone('')
    setQuery({ ...form })
  }

  function handleSelectTrip(id: string) {
    if (id === tripId) return

    // Al cambiar de viaje no queda nada del anterior: se piden las sillas del nuevo
    closeDialog()
    setSelected([])
    setLoadedSeats({ tripId: '', list: [] })
    setFormError('')
    setNotice('')
    setDone('')
    setTripId(id)
  }

  function handleToggleSeat(seat: Seat) {
    const id = seat.id

    if (id === undefined || seat.state !== 'Libre' || busy || !ready) return

    setDone('')
    setNotice('')
    setSelected((old) => toggleSeatId(old, id, MAX_SEATS))
  }

  /** Libera las sillas elegidas y vuelve a pedir la disponibilidad real. */
  function handleCancelSelection() {
    closeDialog()
    setSelected([])
    setFormError('')
    setNotice('')
    setDone('')
    setAttempt((n) => n + 1)
  }

  function openDialog() {
    if (!selectedSeats.length) return

    setFormError('')
    setConfirming(true)

    const d = dialog.current
    if (!d) return

    if (typeof d.showModal === 'function') d.showModal()
    else d.setAttribute('open', '')
  }

  /** Crea la compra (reserva) en el backend. */
  async function handleReserve(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()

    if (
      lock.current ||
      !token ||
      !trip ||
      !ready ||
      !selectedSeats.length ||
      selectedSeats.length !== selected.length
    ) {
      return
    }

    const values = new FormData(e.currentTarget)
    const text = (name: string) => String(values.get(name) ?? '')

    // Mismas reglas que el backend (utils/purchase.ts)
    const passengers = selectedSeats.map((s) =>
      cleanPassenger({
        name: text('nombre' + s.id),
        document: text('documento' + s.id),
      }),
    )

    for (let i = 0; i < passengers.length; i++) {
      const problem = validatePassenger(passengers[i])

      if (problem) {
        setFormError(`Silla ${selectedSeats[i].number}: ${problem}`)
        return
      }
    }

    lock.current = true
    setBusy(true)
    setFormError('')

    try {
      const reservation = await apiRequest<{ id_compra: number }>(
        '/venta/compras',
        token,
        'POST',
        {
          id_viaje: Number(trip.id),
          pasajeros: selectedSeats.map((s, i) => ({
            id_silla: s.id,
            nombre: passengers[i].name,
            documento: passengers[i].document,
          })),
        },
      )

      if (!reservation?.id_compra) {
        throw new Error('La reserva se creó, pero no recibimos su identificador. Consulta tu historial antes de volver a intentarlo.')
      }

      closeDialog()
      setSelected([])
      setNotice('')
      setDone('Reserva creada. Tienes 10 minutos para completar el pago aquí.')
      setPaymentError('')
      setPaymentSuccess(false)
      setPaymentPurchase({
        id: reservation.id_compra,
        trip,
        seats: [...selectedSeats],
        total,
      })

      // Se actualizan historial y disponibilidad, pero el cliente permanece en el pago.
      keepTrip.current = true
      setAttempt((n) => n + 1)
      setQuery((q) => ({ ...q }))
      onPurchased?.()
    } catch (ex) {
      // Posible choque con otra compra: se vuelve a pedir la disponibilidad
            setFormError(
        apiErrorMessage(
          ex,
          (ex as Error).message || 'No se pudo crear la reserva. Intenta de nuevo.',
        ),
      )
      setAttempt((n) => n + 1)
    } finally {
      lock.current = false
      setBusy(false)
    }
  }


  /** Cobra la reserva; solo se envía el código público del banco PSE, nunca credenciales. */
  async function handlePayment(e: FormEvent<HTMLFormElement>, method: PaymentMethod) {
    e.preventDefault()
    const purchase = paymentPurchase
    if (lock.current || !token || !purchase) return

    lock.current = true
    setBusy(true)
    setPaymentError('')
    const paymentForm = new FormData(e.currentTarget)
    const paymentBody: { metodo: PaymentMethod; entidad?: string } = { metodo: method }
    if (method === 'PSE') {
      const entity = String(paymentForm.get('banco') || '')
      if (entity) paymentBody.entidad = entity
    }

    try {
      let result = await apiRequest<{ id_pago: number; estado: string }>(
        '/venta/compras/' + purchase.id + '/pagos',
        token,
        'POST',
        paymentBody,
      )

      if (result.estado === 'PENDIENTE') {
        result = await apiRequest<{ id_pago: number; estado: string }>(
          '/venta/pagos/' + result.id_pago + '/simular-resultado',
          token,
          'POST',
        )
      }

      if (result.estado !== 'APROBADO') {
        throw new Error('El pago no pudo confirmarse. Revisa el método elegido e inténtalo nuevamente.')
      }

      setPaymentSuccess(true)
      setDone('¡Pago aprobado! Tus tiquetes están confirmados.')
      setAttempt((n) => n + 1)
      onPurchased?.()
    } catch (ex) {
      setPaymentError(apiErrorMessage(ex, (ex as Error).message || 'No se pudo procesar el pago.'))
    } finally {
      lock.current = false
      setBusy(false)
    }
  }

  async function handleDownloadTicket() {
    if (!paymentPurchase || downloadingTicket) return
    setDownloadingTicket(true)
    setPaymentError('')
    try {
      await downloadPurchaseReceipt(paymentPurchase.id, token)
    } catch (ex) {
      setPaymentError(apiErrorMessage(ex, (ex as Error).message || 'No se pudo descargar el tiquete.'))
    } finally {
      setDownloadingTicket(false)
    }
  }

  /* ----- Pantalla ----- */
  return (
    <div className="ev">
      <div className="ev-page">
        <div className="ev-bg" aria-hidden="true">
          <img
            src={authBackground}
            srcSet={`${authBackground768} 768w, ${authBackground1200} 1200w, ${authBackground} 1672w`}
            sizes="100vw"
            alt=""
            decoding="async"
          />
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
            cities={cities}
          />

          <section className="ev-glass ev-board ev-up ev-d3">
            <Stepper stage={stage} />

            {done && (
              <p className="ev-msg ev-msg--ok" role="status">
                {done}
              </p>
            )}

            {notice && (
              <p className="ev-msg ev-msg--bad" role="alert">
                {notice}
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
                ready={ready}
                onToggle={handleToggleSeat}
              />

              <InfoPanel
                categories={seatCategories(seats)}
                loggedIn={Boolean(token)}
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

      <PaymentDialog
        key={paymentPurchase?.id ?? 'no-purchase'}
        dialogRef={paymentDialog}
        purchase={paymentPurchase}
        busy={busy}
        error={paymentError}
        success={paymentSuccess}
        downloading={downloadingTicket}
        onSubmit={handlePayment}
        onDownload={handleDownloadTicket}
        onClose={closePaymentDialog}
      />
    </div>
  )
}