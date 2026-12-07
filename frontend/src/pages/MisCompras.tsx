/* =============================================================================
   MIS COMPRAS (área del cliente)
   -----------------------------------------------------------------------------
   1. <PurchaseFlow />  Proceso único de compra (components/PurchaseFlow.tsx),
                        el mismo que usa la ruta "comprar".
   2. Historial         Compras del cliente: pago, cancelación y paginación.

   Estilos: ./MisCompras.css (prefijo .mc-) y ../components/PurchaseFlow.css.
   ============================================================================= */

import { useEffect, useRef, useState, type FormEvent } from 'react'

import {
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  CreditCard,
  Download,
  Search,
  Ticket as TicketIcon,
  XCircle,
  CheckCircle,
} from 'lucide-react'


import { PurchaseFlow } from '../components/PurchaseFlow'
import { ApiError, apiRequest, downloadPurchaseReceipt, type Token } from '../services/api'
import {
  type CancellationResult,
  abandonNotice,
  actionKind,
  canCancelTicket,
  cancellationNotice,
  canPayOrder,
  describeActionError,
  effectiveOrderState,
  orderHint,
  refundQuoteNote,
  stateTone,
} from '../utils/orders'
import { PAGE_SIZE, previousPageIfEmpty } from '../utils/pagination'
import { clock, colombiaTime, dateLabel, go, money } from '../utils/format'

import './MisCompras.css'

/* =============================================================================
   CONSTANTES Y TIPOS
   ============================================================================= */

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
  fecha_compra?: string
  tiquetes: Ticket[]
  pagos: {
    id_pago: number
    estado: string
    metodo: string
    fecha?: string
    entidad?: string | null
  }[]
}

type RefundQuote = {
  id: number
  monto_reembolso: number
  porcentaje_reembolso: number
}

/* =============================================================================
   UTILIDADES
   ============================================================================= */

/** Clase CSS de la etiqueta según el estado de la compra, el tiquete o el pago. */
const badgeClass = (state: string) =>
  stateTone(state) === 'neutral' ? 'mc-badge' : 'mc-badge mc-badge--' + stateTone(state)


/** Color lateral de la tarjeta según el estado de la compra. */
function orderTone(state: string) {
  const tone = badgeClass(state)

  if (tone.includes('--ok')) return 'mc-order--ok'
  if (tone.includes('--wait')) return 'mc-order--wait'
  if (tone.includes('--bad')) return 'mc-order--bad'

  return ''
}

/* =============================================================================
   HISTORIAL DE COMPRAS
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
      pending ? undefined : { metodo: values.get('metodo') },
    )
  }

  const minutes = Math.floor(remaining / 60)
  const seconds = String(remaining % 60).padStart(2, '0')
  
  // El texto visible va dentro del nombre accesible; el número de compra distingue
  // un botón de otro cuando hay varias reservas pendientes.
  const payLabel = busy
    ? 'Procesando…'
    : pending
      ? 'Resolver pago pendiente'
      : 'Simular pago'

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
          <option>NEQUI</option>
        </select>
      </label>

      <p>
        El resultado lo decide la pasarela simulada del servidor: no se procesan
        cobros reales ni se almacenan datos de tarjeta.
      </p>

      <div className="mc-pay__row">
        <button
          type="submit"
          className="mc-btn"
          disabled={busy}
          aria-label={`${payLabel} de la compra ${order.id_compra}`}
        >
          <CreditCard size={18} aria-hidden="true" />
          {payLabel}
        </button>

        <button
          type="button"
          className="mc-btn mc-btn--ghost"
          disabled={busy}
          aria-label={`Abandonar reserva de la compra ${order.id_compra}`}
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
    const canCancel = canCancelTicket(
    ticket.estado,
    colombiaTime(ticket.salida),
    now,
  )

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

            {refundQuoteNote(quote) && (
              <p className="mc-order__hint">{refundQuoteNote(quote)}</p>
            )}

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
            aria-label={`Cancelar tiquete ${ticket.codigo}, silla ${ticket.numero_silla}`}
            onClick={onAskRefund}
          >
            <XCircle size={17} aria-hidden="true" />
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
  onDownload,
  downloading,
}: {
  order: Order
  now: number
  busy: boolean
  quote: RefundQuote | null
  onAction: (path: string, body?: unknown) => void
  onAskRefund: (ticketId: number) => void
  onCloseQuote: () => void
  onDownload: (orderId: number) => void
  downloading: boolean
}) {
  const first = order.tiquetes[0]

  const remaining = Math.max(
    0,
    Math.ceil((colombiaTime(order.fecha_expiracion) - now) / 1000),
  )

   const state = effectiveOrderState(order.estado, remaining)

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
                {dateLabel(colombiaTime(first.salida))}
                {' · '}
                {clock(colombiaTime(first.salida))}
              </>
            )}
          </p>
        </div>

        <div className="mc-order__total">{money(order.total)}</div>
      </div>

            {orderHint(state) && (
        <p className="mc-order__hint">{orderHint(state)}</p>
      )}

      {order.estado === 'PAGADA' && order.tiquetes.some((ticket) => ticket.estado === 'ACTIVO') && (
        <div className="mc-order__downloads">
          <button
            type="button"
            className="mc-btn"
            disabled={busy || downloading}
            onClick={() => onDownload(order.id_compra)}
          >
            <Download size={17} aria-hidden="true" />
            {downloading ? 'Preparando PDF…' : 'Descargar tiquetes (PDF)'}
          </button>
        </div>
      )}

      {canPayOrder(order.estado, remaining) && (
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
  isLast,
  disabled,
  onPrevious,
  onNext,
}: {
  page: number
  count: number
  isLast: boolean
  disabled: boolean
  onPrevious: () => void
  onNext: () => void
}) {
  if (page === 1 && count < PAGE_SIZE) return null
  if (count === 0) return null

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
        disabled={count < PAGE_SIZE || isLast || disabled}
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
  const [lastPage, setLastPage] = useState<number | null>(null)
  const [reload, setReload] = useState(0)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [searchAgain, setSearchAgain] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [now, setNow] = useState(Date.now)
  const [quote, setQuote] = useState<RefundQuote | null>(null)
  const [downloadingOrder, setDownloadingOrder] = useState<number | null>(null)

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

        // Página vacía (por ejemplo, la última tenía justo 20): vuelve a la anterior
        const back = previousPageIfEmpty(page, list.length)

        if (back !== null) {
          setLastPage(back)
          setPage(back)
          return
        }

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
    async function runAction(path: string, body?: unknown, orderId?: number) {
    if (lock.current) return

    lock.current = true
    setBusy(true)
    setError('')
    setSuccess('')
    setSearchAgain(false)

    const kind = actionKind(path)

    try {
      const result = await apiRequest<
        { estado?: string } & Partial<CancellationResult>
      >(path, token, 'POST', body)

      setQuote(null)

      // El backend responde sin error al abandonar una compra que ya no es pendiente
      if (kind === 'abandon' && result?.estado) {
        const text = abandonNotice(result.estado)
        if (text) setError(text)
      }

      // Reembolso que devolvió el backend al cancelar un tiquete
      if (kind === 'cancel' && result?.porcentaje_reembolso !== undefined) {
        setSuccess(cancellationNotice(result as CancellationResult))
      }
    } catch (e) {
        const status =
        e instanceof ApiError ? e.status : e instanceof TypeError ? 0 : undefined
      let orderState: string | undefined

      // En un 409 se consulta el estado real de la compra para explicarlo bien
      if (status === 409 && orderId !== undefined) {
        try {
          orderState = (
            await apiRequest<{ estado: string }>(
              '/venta/compras/' + orderId,
              token,
            )
          ).estado
        } catch {
          /* se muestra el mensaje del backend */
        }
      }

      const notice = describeActionError(
        kind,
        status,
        (e as Error).message,
        orderState,
      )

      setError(notice.text)
      setSearchAgain(notice.searchAgain)
    } finally {
      setLastPage(null)
      setReload((n) => n + 1)
      setBusy(false)
      lock.current = false
    }
  
  }

  async function handleDownloadOrder(orderId: number) {
    if (downloadingOrder !== null) return
    setDownloadingOrder(orderId)
    setError('')
    try {
      await downloadPurchaseReceipt(orderId, token)
    } catch (e) {
      setError((e as Error).message || 'No se pudo descargar el tiquete.')
    } finally {
      setDownloadingOrder(null)
    }
  }

  /** Consulta cuánto se reembolsaría al cancelar un tiquete. */
  async function askRefund(ticketId: number) {
    setError('')
    setSearchAgain(false)
    setSuccess('')

    try {
      const result = await apiRequest<Omit<RefundQuote, 'id'>>(
        '/venta/tiquetes/' + ticketId + '/reembolso-estimado',
        token,
      )

      setQuote({ id: ticketId, ...result })
    } catch (e) {
      const status =
        e instanceof ApiError ? e.status : e instanceof TypeError ? 0 : undefined

      setError(
        describeActionError('cancel', status, (e as Error).message).text,
      )
    }
  }

  function changePage(delta: number) {
    setQuote(null)
    setError('')
    setSearchAgain(false)
    setSuccess('')
    setPage((p) => p + delta)
  }

  /* ----- Pantalla ----- */
  return (
    <main className="mc">
      {/* Parte 1: elegir viaje y sillas */}
      <PurchaseFlow
        token={token}
        onPurchased={() => {
          setPage(1)
          setLastPage(null)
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

                    {success && (
            <div className="mc__notice mc__notice--ok" role="status">
              <CheckCircle size={18} />
              <span>{success}</span>
            </div>
          )}

          {error && (
            <div className="mc__notice" role="status">
              <CircleAlert size={18} />
              <span>{error}</span>

              {searchAgain && (
                <button
                  type="button"
                  className="mc-btn mc-btn--ghost mc__notice-action"
                  onClick={() => go('inicio')}
                >
                  <Search size={16} />
                  Volver a buscar el viaje
                </button>
              )}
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
                  onAction={(path, body) =>
                    void runAction(path, body, order.id_compra)
                  }
                  onAskRefund={(id) => void askRefund(id)}
                  onCloseQuote={() => setQuote(null)}
                  onDownload={(id) => void handleDownloadOrder(id)}
                  downloading={downloadingOrder === order.id_compra}
                />
              ))}
            </div>
          )}

          <Pagination
            page={page}
            isLast={page === lastPage}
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