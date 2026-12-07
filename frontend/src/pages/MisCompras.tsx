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
  ArrowRight,
  CheckCircle2,
  CircleAlert,
  Download,
  Landmark,
  Search,
  Ticket as TicketIcon,
  Smartphone,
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
import { paginateRows } from '../utils/pagination'
import { Pagination as NumberedPagination } from '../components/Pagination'
import { clock, colombiaTime, dateLabel, go, money } from '../utils/format'

import '../components/PurchaseFlow.css'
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

type HistoryPaymentMethod = 'PSE' | 'NEQUI'

function PendingPayment({
  order, remaining, busy, onPay, onAbandon, onDownload, onFinished, downloading,
}: {
  order: Order
  remaining: number
  busy: boolean
  onPay: (method: HistoryPaymentMethod, entity?: string) => Promise<boolean>
  onAbandon: () => void
  onDownload: (orderId: number) => void
  onFinished: () => void
  downloading: boolean
}) {
  const pending = order.pagos.find((payment) => payment.estado === 'PENDIENTE')
  const [method, setMethod] = useState<HistoryPaymentMethod>(
    pending?.metodo === 'NEQUI' ? 'NEQUI' : 'PSE',
  )
  const [bank, setBank] = useState(pending?.entidad ?? '')
  const [open, setOpen] = useState(false)
  const [success, setSuccess] = useState(false)
  const dialogRef = useRef<HTMLDialogElement>(null)
  const minutes = Math.floor(remaining / 60)
  const seconds = String(remaining % 60).padStart(2, '0')

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog || !open || dialog.open) return
    if (typeof dialog.showModal === 'function') dialog.showModal()
    else dialog.setAttribute('open', '')
  }, [open])

  function closePayment() {
    const dialog = dialogRef.current
    if (dialog?.open) {
      if (typeof dialog.close === 'function') dialog.close()
      else dialog.removeAttribute('open')
    }
    setOpen(false)
    if (success) onFinished()
    setSuccess(false)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!event.currentTarget.reportValidity()) return
    if (await onPay(method, method === 'PSE' ? bank : undefined)) setSuccess(true)
  }

  return (
    <>
      <div className="mc-pay">
        <p>Pago de demostración · Reserva válida por <strong>{minutes}:{seconds}</strong></p>
        <p>Completa el pago para confirmar tus sillas. Puedes usar PSE o Nequi.</p>
        <div className="mc-pay__row">
          <button
            type="button"
            className="mc-btn"
            disabled={busy}
            aria-label={`${pending ? 'Resolver pago pendiente' : 'Completar pago'} de la compra ${order.id_compra}`}
            onClick={() => setOpen(true)}
          >
            <Landmark size={18} aria-hidden="true" />
            {pending ? 'Resolver pago pendiente' : 'Completar pago'}
          </button>
          <button
            type="button"
            className="mc-btn mc-btn--ghost"
            disabled={busy}
            aria-label={`Abandonar reserva de la compra ${order.id_compra}`}
            onClick={onAbandon}
          >
            <XCircle size={18} aria-hidden="true" />
            Abandonar reserva
          </button>
        </div>
      </div>

      <div className="ev mc-payment-scope">
      <dialog
        ref={dialogRef}
        className="ev-payment-dialog"
        aria-labelledby={`mc-payment-title-${order.id_compra}`}
        onCancel={(event) => {
          if (busy) event.preventDefault()
          else closePayment()
        }}
      >
        {success ? (
          <section className="ev-payment-success" role="status">
            <span className="ev-payment-success__icon"><CheckCircle2 size={34} /></span>
            <h3 id={`mc-payment-title-${order.id_compra}`}>¡Pago confirmado!</h3>
            <p>Tu compra quedó confirmada y tus tiquetes ya están activos.</p>
            <strong>{money(order.total)} COP</strong>
            <button type="button" className="ev-btn-red ev-payment-download" disabled={downloading} onClick={() => onDownload(order.id_compra)}>
              <Download size={18} aria-hidden="true" />
              {downloading ? 'Preparando tiquetes…' : 'Descargar tiquetes (PDF)'}
            </button>
            <button type="button" className="ev-btn-ghost" onClick={closePayment}>Finalizar</button>
          </section>
        ) : (
          <form onSubmit={handleSubmit} noValidate>
            <div className="ev-payment-heading">
              <span><Landmark size={21} /></span>
              <div>
                <h3 id={`mc-payment-title-${order.id_compra}`}>Completa tu pago</h3>
                <p>Compra {order.id_compra} · Último paso para confirmar tus sillas.</p>
              </div>
            </div>
            <div className="ev-payment-summary">
              <div>
                <strong>{order.tiquetes[0]?.origen} → {order.tiquetes[0]?.destino}</strong>
                <small>{order.tiquetes.length} {order.tiquetes.length === 1 ? 'tiquete' : 'tiquetes'}</small>
              </div>
              <div className="ev-payment-summary__seats">
                {order.tiquetes.map((ticket) => <span key={ticket.id_tiquete}>Silla {ticket.numero_silla}</span>)}
              </div>
              <div className="ev-payment-summary__total">
                <span>Total a pagar</span><strong>{money(order.total)} COP</strong>
              </div>
            </div>
            {pending ? (
              <div className="ev-payment-fields">
                <p>Ya existe un pago pendiente por {pending.metodo}{pending.entidad ? ` · ${pending.entidad}` : ''}. Se consultará su resultado con la pasarela simulada.</p>
              </div>
            ) : (
              <>
                <fieldset className="ev-payment-methods">
                  <legend>Elige cómo quieres pagar</legend>
                  <label className={method === 'PSE' ? 'is-selected' : ''}>
                    <input type="radio" name={`payment-method-${order.id_compra}`} value="PSE" checked={method === 'PSE'} onChange={() => setMethod('PSE')} />
                    <Landmark size={19} aria-hidden="true" />
                    <span><b>PSE</b><small>Débito desde tu banco</small></span>
                  </label>
                  <label className={method === 'NEQUI' ? 'is-selected' : ''}>
                    <input type="radio" name={`payment-method-${order.id_compra}`} value="NEQUI" checked={method === 'NEQUI'} onChange={() => setMethod('NEQUI')} />
                    <Smartphone size={19} aria-hidden="true" />
                    <span><b>Nequi</b><small>Pago desde tu celular</small></span>
                  </label>
                </fieldset>
                {method === 'PSE' && (
                  <div className="ev-payment-fields">
                    <label>Banco
                      <select name="banco" required value={bank} onChange={(event) => setBank(event.target.value)}>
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
                      <label>Tipo de persona
                        <select name="tipo_persona" defaultValue="NATURAL">
                          <option value="NATURAL">Natural</option><option value="JURIDICA">Jurídica</option>
                        </select>
                      </label>
                      <label>Tipo de documento
                        <select name="tipo_documento" defaultValue="CC">
                          <option value="CC">Cédula</option><option value="CE">Cédula de extranjería</option>
                          <option value="NIT">NIT</option><option value="TI">Tarjeta de identidad</option><option value="PA">Pasaporte</option>
                        </select>
                      </label>
                    </div>
                    <label>Número de documento
                      <input name="documento_pse" required inputMode="numeric" maxLength={15} placeholder="Tu número de documento" />
                    </label>
                    <label>Correo electrónico
                      <input name="correo_pse" type="email" required autoComplete="email" placeholder="correo@ejemplo.com" />
                    </label>
                    <p className="ev-payment-note">Pago de demostración. No ingreses claves, PIN ni datos de acceso bancario.</p>
                  </div>
                )}
                {method === 'NEQUI' && (
                  <div className="ev-payment-fields">
                    <label>Número de celular asociado a Nequi
                      <input name="nequi_phone" type="tel" required inputMode="numeric" pattern="[0-9]{10}" minLength={10} maxLength={10} placeholder="Ej. 3001234567" />
                    </label>
                    <p className="ev-payment-note">Ingresa los 10 dígitos del celular asociado a Nequi. Nunca compartas tu clave ni códigos de seguridad.</p>
                  </div>
                )}
              </>
            )}
            <div className="ev-acts ev-payment-actions">
              <button type="button" className="ev-btn-ghost" disabled={busy} onClick={closePayment}>Pagar más tarde</button>
              <button type="submit" className="ev-btn-red" disabled={busy}>
                {busy ? 'Procesando pago…' : pending ? 'Consultar pago' : 'Pagar ahora'}
                <ArrowRight size={18} aria-hidden="true" />
              </button>
            </div>
            <p className="ev-payment-demo">Pago de demostración: el resultado lo determina el servidor; no se realiza un cobro bancario real.</p>
          </form>
        )}
      </dialog>
      </div>
    </>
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
  onPay,
  paymentConfirmed,
  onFinishedPayment,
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
  onPay: (method: HistoryPaymentMethod, entity?: string) => Promise<boolean>
  paymentConfirmed: boolean
  onFinishedPayment: () => void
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

      {(canPayOrder(order.estado, remaining) || paymentConfirmed) && (
        <PendingPayment
          order={order}
          remaining={remaining}
          busy={busy}
          onPay={onPay}
          onDownload={onDownload}
          onFinished={onFinishedPayment}
          downloading={downloading}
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
  const [pageSize, setPageSize] = useState(10)
  const [reload, setReload] = useState(0)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [paymentConfirmationOrder, setPaymentConfirmationOrder] = useState<number | null>(null)
  const [searchAgain, setSearchAgain] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [now, setNow] = useState(Date.now)
  const [quote, setQuote] = useState<RefundQuote | null>(null)
  const [downloadingOrder, setDownloadingOrder] = useState<number | null>(null)

  const lock = useRef(false)

  /* ----- Consultar todas las compras para paginar igual que Destinos ----- */
  useEffect(() => {
    let active = true
    setLoading(true)

    async function loadAllOrders() {
      try {
        const all: Order[] = []
        let requestedPage = 1
        let chunk: Order[]
        do {
          chunk = await apiRequest<Order[]>(
            `/venta/mis-compras?size=100&page=${requestedPage}`,
            token,
          )
          if (!active) return
          all.push(...chunk)
          requestedPage += 1
        } while (chunk.length === 100)

        setOrders(all)
        setNow(Date.now())
      } catch (e) {
        if (active) setError((e as Error).message)
      } finally {
        if (active) setLoading(false)
      }
    }

    void loadAllOrders()
    return () => { active = false }
  }, [token, reload])

  /* ----- Temporizador de las reservas pendientes ----- */
  useEffect(() => {
    const needsClock = orders.some((order) =>
      order.estado === 'PENDIENTE' || order.tiquetes.some((ticket) => ticket.estado === 'ACTIVO'),
    )
    if (!needsClock) return

    const timer = setInterval(() => setNow(Date.now()), 1000)

    return () => clearInterval(timer)
  }, [orders])

  const paged = paginateRows(orders, page, pageSize)
  const firstOrder = paged.total === 0 ? 0 : (paged.page - 1) * pageSize + 1
  const lastOrder = firstOrder === 0 ? 0 : firstOrder + paged.rows.length - 1

  useEffect(() => {
    if (page > paged.pages) setPage(paged.pages)
  }, [page, paged.pages])

  /* ----- Acciones sobre compras y tiquetes ----- */

  /** Paga una reserva desde el historial con los métodos del checkout. */
  async function payPendingOrder(
    order: Order,
    method: HistoryPaymentMethod,
    entity?: string,
  ): Promise<boolean> {
    if (lock.current) return false
    lock.current = true
    setBusy(true)
    setError('')
    setSuccess('')
    setSearchAgain(false)

    try {
      const existing = order.pagos.find((payment) => payment.estado === 'PENDIENTE')
      let result: { id_pago: number; estado: string }
      if (existing) {
        result = await apiRequest<{ id_pago: number; estado: string }>(
          `/venta/pagos/${existing.id_pago}/simular-resultado`, token, 'POST',
        )
      } else {
        result = await apiRequest<{ id_pago: number; estado: string }>(
          `/venta/compras/${order.id_compra}/pagos`, token, 'POST',
          { metodo: method, ...(method === 'PSE' && entity ? { entidad: entity } : {}) },
        )
      }

      if (result.estado === 'PENDIENTE') {
        result = await apiRequest<{ id_pago: number; estado: string }>(
          `/venta/pagos/${result.id_pago}/simular-resultado`, token, 'POST',
        )
      }
      if (result.estado !== 'APROBADO') {
        throw new Error('El pago no pudo confirmarse. Revisa el método elegido e inténtalo nuevamente.')
      }
      setSuccess('¡Pago aprobado! Tus tiquetes están confirmados.')
      setPaymentConfirmationOrder(order.id_compra)
      setOrders((current) => current.map((item) =>
        item.id_compra === order.id_compra
          ? {
              ...item,
              estado: 'PAGADA',
              tiquetes: item.tiquetes.map((ticket) => ({ ...ticket, estado: 'ACTIVO' })),
              pagos: item.pagos.map((payment) =>
                payment.estado === 'PENDIENTE'
                  ? { ...payment, estado: 'APROBADO' }
                  : payment,
              ),
            }
          : item,
      ))
      setQuote(null)
      setReload((value) => value + 1)
      return true
    } catch (e) {
      const status = e instanceof ApiError ? e.status : e instanceof TypeError ? 0 : undefined
      let orderState: string | undefined
      if (status === 409 || status === 410) {
        try {
          orderState = (await apiRequest<{ estado: string }>(
            '/venta/compras/' + order.id_compra, token,
          )).estado
        } catch { /* conserva el mensaje original */ }
      }
      const notice = describeActionError('pay', status, (e as Error).message, orderState)
      setError(notice.text)
      setSearchAgain(notice.searchAgain)
      setReload((value) => value + 1)
      return false
    } finally {
      setBusy(false)
      lock.current = false
    }
  }

  /** Ejecuta una operación POST (abandonar o cancelar) y recarga. */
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

  /* ----- Pantalla ----- */
  return (
    <main className="mc">
      {/* Parte 1: elegir viaje y sillas */}
      <PurchaseFlow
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
              {paged.rows.map((order) => (
                <OrderCard
                  key={order.id_compra}
                  order={order}
                  now={now}
                  busy={busy}
                  quote={quote}
                  onAction={(path, body) =>
                    void runAction(path, body, order.id_compra)
                  }
                  onPay={(method, entity) => payPendingOrder(order, method, entity)}
                  paymentConfirmed={paymentConfirmationOrder === order.id_compra}
                  onFinishedPayment={() => {
                    setPaymentConfirmationOrder(null)
                    setReload((value) => value + 1)
                  }}
                  onAskRefund={(id) => void askRefund(id)}
                  onCloseQuote={() => setQuote(null)}
                  onDownload={(id) => void handleDownloadOrder(id)}
                  downloading={downloadingOrder === order.id_compra}
                />
              ))}
            </div>
          )}

          {paged.total > 0 && (
            <div className="mc__pagination-footer">
              <div className="mc__pagination-info">
                <p aria-live="polite">Mostrando {firstOrder} - {lastOrder} de {paged.total} compras</p>
                <label>
                  Mostrar
                  <select
                    value={pageSize}
                    onChange={(event) => {
                      setPageSize(Number(event.target.value))
                      setPage(1)
                    }}
                  >
                    {[10, 20, 50].map((size) => <option key={size} value={size}>{size}</option>)}
                  </select>
                  por página
                </label>
              </div>
              <NumberedPagination
                page={paged.page}
                pages={paged.pages}
                onChange={setPage}
                label="Paginación del historial de viajes"
              />
            </div>
          )}
        </section>
      </div>
    </main>
  )
}