import { useEffect, useState } from 'react'
import { Armchair, Clock3 } from 'lucide-react'
import { Notice, Title } from '../components/UI'
import type { Trip, Purchase, Passenger, Payment } from '../types/travel'
import { seatsFor, premiumSurcharge } from '../data/demo'
import { clock, money, total, dateLabel } from '../utils/format'
type Props = {
  trip: Trip
  orders: Purchase[]
  order?: Purchase
  reserve: (rows: Passenger[]) => void
  pay: (method: string, r: Payment['result']) => void
  abandon: () => void
  payment?: Payment
}
export function Checkout({
  trip,
  orders,
  order,
  reserve,
  pay,
  abandon,
  payment,
}: Props) {
  const [rows, setRows] = useState<Passenger[]>([]),
    [method, setMethod] = useState('Tarjeta'),
    [result, setResult] = useState<Payment['result']>('Aprobado'),
    [review, setReview] = useState(false)
  const [now, tick] = useState(Date.now)
  useEffect(() => {
    const timer = setInterval(() => tick(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])
  const left = order ? Math.max(0, Math.ceil((order.expires - now) / 1000)) : 0
  const seatList = seatsFor(trip, orders, now)
  function toggle(number: number, price: number) {
    setReview(false)
    setRows((old) =>
      old.some((p) => p.seat === number)
        ? old.filter((p) => p.seat !== number)
        : [...old, { name: '', document: '', seat: number, price }],
    )
  }
  return (
    <main className="wrap narrow section">
      <Title
        label="Compra de tiquetes"
        title={trip.origin + ' → ' + trip.destination}
      />
      <p>
        {dateLabel(trip.departure)} · {clock(trip.departure)} ·{' '}
        {money(trip.price)} por pasajero
      </p>
      <Notice>
        Demostración académica. Usa datos ficticios. El pago simulado no genera
        cobros.
      </Notice>
      {!order ? (
        <>
          <section className="card section">
            <h2>Elige tus sillas</h2>
            <p>
              Normal incluye una silla estándar por {money(trip.price)}. Premium incluye una silla más amplia y reclinable por {money(trip.price + premiumSurcharge)} (+{money(premiumSurcharge)}). Puedes combinar ambas clases en una compra.
            </p>
            <div className="seats">
              {seatList.map((s) => (
                <button
                  key={s.number}
                  aria-pressed={rows.some((p) => p.seat === s.number)}
                  aria-label={
                    'Silla ' +
                    s.number +
                    ', ' +
                    (s.premium ? 'Premium' : 'Normal') +
                    ', ' +
                    s.state
                  }
                  disabled={
                    s.state !== 'Libre' ||
                    (rows.length >= 5 && !rows.some((p) => p.seat === s.number))
                  }
                  onClick={() => toggle(s.number, trip.price + s.surcharge)}
                >
                  <Armchair size={17} />
                  {s.number} · {s.premium ? 'Premium' : 'Normal'}
                </button>
              ))}
            </div>
          </section>
          {rows.length > 0 && (
            <form
              className="card stack"
              onSubmit={(e) => {
                e.preventDefault()
                if (review) reserve(rows)
                else setReview(true)
              }}
            >
              <h2>{review ? 'Revisa tu compra' : 'Datos de los pasajeros'}</h2>
              {rows.map((p, i) => (
                <fieldset key={p.seat}>
                  <legend>
                    Silla {p.seat} · {seatList.find(s => s.number === p.seat)?.premium ? 'Premium' : 'Normal'} · {money(p.price)}
                  </legend>
                  {review ? (
                    <p>
                      {p.name} · Documento {p.document}
                    </p>
                  ) : (
                    <div className="fields">
                      {(['name', 'document'] as const).map((k) => (
                        <label key={k}>
                          {k === 'name' ? 'Nombre completo' : 'Documento'}
                          <input
                            required
                            pattern={
                              k === 'name' ? '.*\\S.*' : '[A-Za-z0-9]{3,20}'
                            }
                            maxLength={k === 'name' ? 100 : 20}
                            value={p[k]}
                            onChange={(e) =>
                              setRows(
                                rows.map((row, j) =>
                                  j === i
                                    ? { ...row, [k]: e.target.value }
                                    : row,
                                ),
                              )
                            }
                          />
                        </label>
                      ))}
                    </div>
                  )}
                </fieldset>
              ))}
              <strong>Total {money(total(rows))}</strong>
              {review && (
                <button
                  className="secondary"
                  type="button"
                  onClick={() => setReview(false)}
                >
                  Editar pasajeros
                </button>
              )}
              <button>
                {review ? 'Reservar y continuar al pago' : 'Revisar compra'}
              </button>
            </form>
          )}
        </>
      ) : (
        <section className="card section stack">
          <h2>
            {order.state === 'Pagada'
              ? 'Pago aprobado'
              : order.state === 'Pendiente'
                ? 'Pago simulado'
                : 'Reserva ' + order.state.toLowerCase()}
          </h2>
          <p>
            {order.passengers.length} pasajero(s) · Total{' '}
            {money(total(order.passengers))}
          </p>
          {order.state === 'Pendiente' && left > 0 ? (
            <>
              <p>
                <Clock3 size={16} /> Tiempo restante {Math.floor(left / 60)}:
                {String(left % 60).padStart(2, '0')}
              </p>
              {payment && (
                <Notice>
                  {payment.result === 'Rechazado'
                    ? 'Pago rechazado. Puedes reintentar mientras la reserva esté vigente.'
                    : 'Pago pendiente de confirmación.'}
                </Notice>
              )}
              <label>
                Método
                <select
                  disabled={payment?.result === 'Pendiente'}
                  value={method}
                  onChange={(e) => setMethod(e.target.value)}
                >
                  <option>Tarjeta</option>
                  <option>PSE</option>
                </select>
              </label>
              <label>
                Resultado de prueba
                <select
                  value={result}
                  onChange={(e) =>
                    setResult(e.target.value as Payment['result'])
                  }
                >
                  <option>Aprobado</option>
                  <option>Rechazado</option>
                  <option>Pendiente</option>
                </select>
              </label>
              <button
                disabled={
                  payment?.result === 'Pendiente' && result === 'Pendiente'
                }
                onClick={() => pay(method, result)}
              >
                {payment?.result === 'Pendiente'
                  ? 'Resolver pago pendiente'
                  : 'Simular pago'}
              </button>
              <button className="secondary" onClick={abandon}>
                Abandonar compra
              </button>
            </>
          ) : (
            <a className="button" href="#cuenta">
              Ir a mis viajes
            </a>
          )}
        </section>
      )}
    </main>
  )
}
