import { useEffect, useState, useRef } from 'react'

import {
  Armchair,
  Bus,
  Check,
  RefreshCw,
  ShieldCheck,
  DoorOpen,
} from 'lucide-react'

import { Notice, Title, LinkButton } from '../components/UI'
import { travelApi, apiRequest, type Token } from '../services/api'
import type { Trip, Seat } from '../types/travel'
import { dateLabel, clock, money, go } from '../utils/format'

import './seat-map.css'

export function SeatMap({
  trip,
  token,
}: {
  trip: Trip
  token?: Token
}) {
  const [seats, setSeats] = useState<Seat[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [ready, setReady] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [selected, setSelected] = useState<number[]>([])
  const [busy, setBusy] = useState(false)

  const locked = useRef(false)

  // Consultar disponibilidad real de las sillas

  useEffect(() => {
    let active = true

    setLoading(true)
    setReady(false)

    travelApi
      .seats(trip.id)
      .then((list) => {
        if (active) {
          setSeats(
            [...list].sort((a, b) => a.number - b.number),
          )

          setSelected((previous) =>
            previous.filter((id) =>
              list.some(
                (s) => s.id === id && s.state === 'Libre',
              ),
            ),
          )

          setReady(true)
        }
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
  }, [trip.id, attempt])

  // Sillas seleccionadas y precio total

  const selectedSeats = seats.filter(
    (s) => s.id !== undefined && selected.includes(s.id),
  )

  const totalPrice = selectedSeats.reduce(
    (sum, s) => sum + trip.price + s.surcharge,
    0,
  )

  const available = seats.filter(
    (s) => s.state === 'Libre',
  ).length

  // Seleccionar o quitar una silla

  function selectSeat(seat: Seat) {
    const id = seat.id

    if (
      id === undefined ||
      !token ||
      busy ||
      loading ||
      !ready ||
      seat.state !== 'Libre'
    ) {
      return
    }

    setSelected((previous) => {
      if (previous.includes(id)) {
        return previous.filter((n) => n !== id)
      }

      if (previous.length >= 5) {
        return previous
      }

      return [...previous, id]
    })
  }

  return (
    <main className="wrap section seatmap-page">
      <Title
        label="Selecciona tus sillas"
        title={trip.origin + ' → ' + trip.destination}
      />

      {/* Información del viaje */}

      <div className="seatmap-trip-info">
        <div className="seatmap-trip-icon">
          <Bus size={26} />
        </div>

        <div>
          <strong>Viaje intermunicipal</strong>

          <p>
            {dateLabel(trip.departure)}
            {' · '}
            {clock(trip.departure)}
            {' · Bus '}
            {trip.bus}
          </p>
        </div>

        <span className="seatmap-availability">
          {ready
            ? `${available} sillas disponibles`
            : 'Consultando disponibilidad'}
        </span>
      </div>

      {error && <Notice>{error}</Notice>}

      {loading && (
        <p role="status">Consultando disponibilidad…</p>
      )}

      <form
        className="seatmap-layout"
        onSubmit={async (e) => {
          e.preventDefault()

          if (
            locked.current ||
            !token ||
            loading ||
            !ready ||
            !selected.length ||
            selected.length > 5 ||
            selectedSeats.length !== selected.length
          ) {
            return
          }

          locked.current = true
          setBusy(true)
          setError('')

          const values = new FormData(e.currentTarget)

          try {
            await apiRequest(
              '/venta/compras',
              token,
              'POST',
              {
                id_viaje: Number(trip.id),

                pasajeros: selected.map((id) => ({
                  id_silla: id,
                  nombre: values.get('nombre' + id),
                  documento: values.get('documento' + id),
                })),
              },
            )

            go('cuenta')
          } catch (ex) {
            setError((ex as Error).message)
            setAttempt((n) => n + 1)
          } finally {
            locked.current = false
            setBusy(false)
          }
        }}
      >
        {/* Mapa del autobús */}

        <section className="card seatmap-panel">
          <div className="seatmap-heading">
            <div>
              <h2>Elige tu asiento</h2>

              <p>
                Puedes seleccionar hasta 5 sillas por compra.
              </p>
            </div>

            <Bus size={28} />
          </div>

          {/* Leyenda de colores */}

          <div className="seatmap-legend">
            <span>
              <i className="legend-normal" />
              Normal
            </span>

            <span>
              <i className="legend-premium" />
              Premium
            </span>

            <span>
              <i className="legend-reserved" />
              Reservada
            </span>

            <span>
              <i className="legend-occupied" />
              Ocupada
            </span>

            <span>
              <i className="legend-selected" />
              Seleccionada
            </span>
          </div>

          {/* Estructura del autobús */}

          <div className="seatmap-bus">
            <div className="seatmap-windshield" />

            <div className="seatmap-cabin">
              <div className="seatmap-driver">
                <svg
                  viewBox="0 0 48 48"
                  width="42"
                  height="42"
                  aria-hidden="true"
                >
                  <circle
                    cx="24"
                    cy="24"
                    r="19"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="4"
                  />

                  <circle
                    cx="24"
                    cy="24"
                    r="5"
                    fill="currentColor"
                  />

                  <path
                    d="M6 18 L24 24 L42 18 M24 24 V43"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="4"
                  />
                </svg>

                <small>Conductor</small>
              </div>

              <div className="seatmap-door">
                <DoorOpen size={25} />
                <small>Entrada</small>
              </div>
            </div>

            <div className="seatmap-divider" />

            {/* Sillas de la base de datos */}

            <div className="seatmap-grid">
              {seats.map((s, index) => {
                const isSelected =
                  s.id !== undefined &&
                  selected.includes(s.id)

                const status = isSelected
                  ? 'selected'
                  : s.state === 'Ocupada'
                    ? 'occupied'
                    : s.state === 'Reservada'
                      ? 'reserved'
                      : s.premium
                        ? 'premium'
                        : 'normal'

                return (
                  <button
                    key={s.id ?? s.number}
                    type="button"
                    className={'seatmap-seat seat-' + status}
                    style={{
                      gridColumn: [1, 2, 4, 5][index % 4],
                    }}
                    aria-pressed={isSelected}
                    aria-label={
                      `Silla ${s.number}, ` +
                      `${s.premium ? 'Premium' : 'Normal'}, ` +
                      `${s.state}, ` +
                      money(trip.price + s.surcharge)
                    }
                    title={
                      `Silla ${s.number} · ${s.state} · ` +
                      money(trip.price + s.surcharge)
                    }
                    disabled={
                      s.id === undefined ||
                      !token ||
                      loading ||
                      !ready ||
                      busy ||
                      s.state !== 'Libre' ||
                      (!isSelected && selected.length >= 5)
                    }
                    onClick={() => selectSeat(s)}
                  >
                    {isSelected ? (
                      <Check size={25} />
                    ) : (
                      <Armchair size={25} />
                    )}

                    <strong>
                      {String(s.number).padStart(2, '0')}
                    </strong>

                    <small>
                      {s.premium ? 'Premium' : 'Normal'}
                    </small>

                    <span className="seatmap-seat-price">
                      {money(trip.price + s.surcharge)}
                    </span>

                    {s.state !== 'Libre' && (
                      <small>{s.state}</small>
                    )}
                  </button>
                )
              })}
            </div>

            {!loading && ready && !seats.length && (
              <p>No hay sillas configuradas para este viaje.</p>
            )}

            <div className="seatmap-rear">
              Parte trasera
            </div>
          </div>

          <button
            type="button"
            className="secondary seatmap-refresh"
            disabled={busy || loading}
            onClick={() => {
              setError('')
              setAttempt((n) => n + 1)
            }}
          >
            <RefreshCw size={17} />
            Actualizar disponibilidad
          </button>
        </section>

        {/* Resumen de la reserva */}

        <aside className="card seatmap-summary">
          <h2>Tu reserva</h2>

          <p>Revisa los datos antes de continuar.</p>

          <div className="seatmap-counter">
            <Armchair size={23} />

            <div>
              <strong>{selected.length} de 5</strong>
              <small>Sillas seleccionadas</small>
            </div>
          </div>

          {!selected.length && (
            <div className="seatmap-empty">
              <Armchair size={32} />

              <p>
                Selecciona una silla disponible para
                comenzar tu reserva.
              </p>
            </div>
          )}

          {selectedSeats.map((s) => (
            <div
              className="seatmap-passenger"
              key={s.id}
            >
              <div className="seatmap-passenger-title">
                <strong>Silla {s.number}</strong>

                <span>
                  {money(trip.price + s.surcharge)}
                </span>
              </div>

              <small>
                {s.premium ? 'Categoría Premium' : 'Categoría Normal'}
              </small>

              <label>
                Nombre del pasajero

                <input
                  name={'nombre' + s.id}
                  placeholder="Nombre completo"
                  required
                  maxLength={100}
                  disabled={busy}
                />
              </label>

              <label>
                Documento

                <input
  type="text"
  name={'documento' + s.id}
  placeholder="Número de documento"
  inputMode="numeric"
  pattern="[0-9]{1,10}"
  title="Ingresa únicamente números, máximo 10 dígitos"
  required
  maxLength={10}
  disabled={busy}
  onChange={(e) => {
    e.target.value = e.target.value
      .replace(/[^0-9]/g, '')
      .slice(0, 10)
  }}
/>
              </label>

              <button
                type="button"
                className="seatmap-remove"
                disabled={busy || loading}
                onClick={() =>
                  setSelected((previous) =>
                    previous.filter((id) => id !== s.id),
                  )
                }
              >
                Quitar silla
              </button>
            </div>
          ))}

          <div className="seatmap-total">
            <span>Total de la reserva</span>

            <strong aria-live="polite">
              {money(totalPrice)}
            </strong>

            <small>Pesos colombianos (COP)</small>
          </div>

          {token ? (
            <button
              type="submit"
              className="seatmap-confirm"
              disabled={
                !selected.length ||
                busy ||
                loading ||
                !ready
              }
            >
              <Check size={19} />

              {busy
                ? 'Procesando reserva…'
                : 'Confirmar reserva'}
            </button>
          ) : (
            <LinkButton href="ingresar">
              Iniciar sesión para reservar
            </LinkButton>
          )}

          <div className="seatmap-security">
            <ShieldCheck size={22} />

            <small>
              Una vez confirmada, tendrás 10 minutos
              para completar el pago de tu reserva.
            </small>
          </div>
        </aside>
      </form>

      <div className="seatmap-back">
        <LinkButton href="inicio">
          Volver al buscador
        </LinkButton>
      </div>
    </main>
  )
}
