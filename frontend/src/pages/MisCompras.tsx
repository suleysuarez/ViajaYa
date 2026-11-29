import { useState, useEffect, useRef } from 'react'

import {
  Search,
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  CreditCard,
  XCircle,
} from 'lucide-react'

import { Notice, Title, Empty } from '../components/UI'
import { apiRequest, type Token } from '../services/api'
import { money, clock, dateLabel, go } from '../utils/format'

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

  const [quote, setQuote] = useState<{
    id: number
    monto_reembolso: number
    porcentaje_reembolso: number
  } | null>(null)

  const lock = useRef(false)

  // Consultar compras del cliente

  useEffect(() => {
    let active = true

    setLoading(true)

    apiRequest<Order[]>(
      '/venta/mis-compras?size=20&page=' + page,
      token,
    )
      .then((v) => {
        if (active) {
          setOrders(v)
          setNow(Date.now())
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
  }, [token, page, reload])

  // Temporizador de las reservas pendientes

  useEffect(() => {
    if (!orders.some((o) => o.estado === 'PENDIENTE')) {
      return
    }

    const timer = setInterval(() => {
      setNow(Date.now())
    }, 1000)

    return () => clearInterval(timer)
  }, [orders])

  // Ejecutar operaciones sobre compras y tiquetes

  async function action(path: string, body?: unknown) {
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

  return (
    <main className="wrap section">
      <Title
        label="Área del cliente"
        title="Mis viajes"
      />

      {/* Botones de navegación */}

      <div
        className="inline"
        style={{
          marginBottom: '24px',
          marginTop: '20px',
          gap: '12px',
        }}
      >
        <button
          type="button"
          disabled={busy}
          onClick={() => go('inicio')}
        >
          <Search size={18} />
          Buscar otro viaje
        </button>

        {selected && (
          <button
            type="button"
            className="secondary"
            disabled={busy}
            onClick={() => go('comprar')}
          >
            <ArrowLeft size={18} />
            Volver al viaje seleccionado
          </button>
        )}
      </div>

      {/* Mensajes de error */}

      {error && <Notice>{error}</Notice>}

      {/* Historial de compras */}

      {loading ? (
        <p role="status">Cargando compras…</p>
      ) : !orders.length ? (
        <Empty title="Sin compras en esta página">
          Las reservas y los tiquetes aparecerán aquí.
        </Empty>
      ) : (
        orders.map((o) => {
          const t = o.tiquetes[0]

          const remaining = Math.max(
            0,
            Math.ceil(
              (
                Date.parse(o.fecha_expiracion + '-05:00') -
                now
              ) / 1000,
            ),
          )

          const pending = o.pagos.find(
            (p) => p.estado === 'PENDIENTE',
          )

          return (
            <article
              className="card stack"
              key={o.id_compra}
              style={{ marginBottom: '20px' }}
            >
              <h2>
                {t
                  ? `${t.origen} → ${t.destino}`
                  : `Compra ${o.id_compra}`}
              </h2>

              <p>
                Compra {o.id_compra}

                {t && (
                  <>
                    {' · '}
                    {dateLabel(
                      Date.parse(t.salida + '-05:00'),
                    )}
                    {' · '}
                    {clock(
                      Date.parse(t.salida + '-05:00'),
                    )}
                  </>
                )}

                {' · '}
                {money(o.total)}
                {' · '}

                {o.estado === 'PENDIENTE' && !remaining
                  ? 'EXPIRADA'
                  : o.estado}
              </p>

              {/* Pago de reservas pendientes */}

              {o.estado === 'PENDIENTE' &&
                remaining > 0 && (
                  <form
                    className="card stack"
                    onSubmit={(e) => {
                      e.preventDefault()

                      const v = new FormData(
                        e.currentTarget,
                      )

                      void action(
                        pending
                          ? '/venta/pagos/' +
                              pending.id_pago +
                              '/simular-resultado'
                          : '/venta/compras/' +
                              o.id_compra +
                              '/pagos',
                        {
                          ...(!pending && {
                            metodo: v.get('metodo'),
                          }),
                          resultado_simulado:
                            v.get('resultado'),
                        },
                      )
                    }}
                  >
                    <p>
                      Pago de demostración · Reserva
                      válida por{' '}
                      <strong>
                        {Math.floor(remaining / 60)}:
                        {String(
                          remaining % 60,
                        ).padStart(2, '0')}
                      </strong>
                    </p>

                    <label>
                      Método de pago

                      <select
                        name="metodo"
                        disabled={!!pending || busy}
                        defaultValue={
                          pending?.metodo || 'TARJETA'
                        }
                      >
                        <option>TARJETA</option>
                        <option>PSE</option>
                      </select>
                    </label>

                    <label>
                      Resultado simulado

                      <select
                        name="resultado"
                        disabled={busy}
                      >
                        <option>APROBADO</option>
                        <option>RECHAZADO</option>

                        {!pending && (
                          <option>PENDIENTE</option>
                        )}
                      </select>
                    </label>

                    <button
                      type="submit"
                      disabled={busy}
                    >
                      <CreditCard size={18} />

                      {busy
                        ? 'Procesando…'
                        : pending
                          ? 'Resolver pago pendiente'
                          : 'Simular pago'}
                    </button>

                    <button
                      disabled={busy}
                      type="button"
                      className="secondary"
                      onClick={() => {
                        if (
                          window.confirm(
                            '¿Deseas abandonar esta reserva?',
                          )
                        ) {
                          void action(
                            '/venta/compras/' +
                              o.id_compra +
                              '/abandonar',
                          )
                        }
                      }}
                    >
                      <XCircle size={18} />
                      Abandonar reserva
                    </button>
                  </form>
                )}

              {/* Información de los tiquetes */}

              {o.tiquetes.map((t) => (
                <div
                  className="ledger"
                  key={t.id_tiquete}
                >
                  <span>
                    {t.nombre_pasajero}
                    {' · Silla '}
                    {t.numero_silla}

                    {t.clase_pasaje &&
                      ' · ' +
                        (t.clase_pasaje === 'PREMIUM'
                          ? 'Premium'
                          : 'Normal')}

                    {' · '}
                    {money(t.valor)}

                    <small>
                      {t.codigo} · {t.estado}
                    </small>
                  </span>

                  {/* Cancelación y reembolso */}

                  {t.estado === 'ACTIVO' &&
                    Date.parse(t.salida + '-05:00') >
                      now &&
                    (quote?.id === t.id_tiquete ? (
                      <div
                        className="stack"
                        style={{ gap: '12px' }}
                      >
                        <p>
                          Reembolso del{' '}
                          {quote.porcentaje_reembolso}%
                          {' · '}
                          {money(quote.monto_reembolso)}
                        </p>

                        <div
                          className="inline"
                          style={{ gap: '12px' }}
                        >
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() =>
                              void action(
                                '/venta/tiquetes/' +
                                  t.id_tiquete +
                                  '/cancelar',
                              )
                            }
                          >
                            {busy
                              ? 'Procesando…'
                              : 'Confirmar cancelación'}
                          </button>

                          <button
                            type="button"
                            className="secondary"
                            disabled={busy}
                            onClick={() => setQuote(null)}
                          >
                            <ArrowLeft size={16} />
                            Volver
                          </button>
                        </div>
                      </div>
                    ) : (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={async () => {
                          setError('')

                          try {
                            const q = await apiRequest<{
                              monto_reembolso: number
                              porcentaje_reembolso: number
                            }>(
                              '/venta/tiquetes/' +
                                t.id_tiquete +
                                '/reembolso-estimado',
                              token,
                            )

                            setQuote({
                              id: t.id_tiquete,
                              ...q,
                            })
                          } catch (e) {
                            setError(
                              (e as Error).message,
                            )
                          }
                        }}
                      >
                        <XCircle size={17} />
                        Cancelar tiquete
                      </button>
                    ))}
                </div>
              ))}
            </article>
          )
        })
      )}

      {/* Paginación */}

      {(page > 1 || orders.length >= 20) && (
        <div
          className="inline"
          style={{
            marginTop: '24px',
            justifyContent: 'center',
            alignItems: 'center',
            gap: '16px',
          }}
        >
          <button
            type="button"
            className="secondary"
            disabled={page === 1 || loading || busy}
            onClick={() => {
              setQuote(null)
              setError('')
              setPage((p) => p - 1)
            }}
          >
            <ChevronLeft size={18} />
            Anterior
          </button>

          <span>Página {page}</span>

          <button
            type="button"
            className="secondary"
            disabled={
              orders.length < 20 || loading || busy
            }
            onClick={() => {
              setQuote(null)
              setError('')
              setPage((p) => p + 1)
            }}
          >
            Siguiente
            <ChevronRight size={18} />
          </button>
        </div>
      )}
    </main>
  )
}
