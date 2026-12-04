/* =============================================================================
   Estados de las compras y los tiquetes (historial del cliente).
   Estados reales del backend:
     - Compra:  PENDIENTE · PAGADA · EXPIRADA · RECHAZADA   (+ CANCELADA si el backend la agrega)
     - Tiquete: PENDIENTE · ACTIVO · CANCELADO · ANULADO
   Aquí se decide el color, el texto de ayuda y qué acciones se permiten, para
   que la pantalla no repita estas reglas en varios sitios.
   ============================================================================= */

export type Tone = 'ok' | 'wait' | 'bad' | 'neutral'
import { money } from './format'

const OK = ['PAGADA', 'ACTIVO', 'APROBADO']
const WAIT = ['PENDIENTE']
const BAD = [
  'EXPIRADA',
  'RECHAZADA',
  'RECHAZADO',
  'CANCELADA',
  'CANCELADO',
  'ANULADO',
]

/** Color de la etiqueta según el estado (de compra, tiquete o pago). */
export function stateTone(state: string): Tone {
  if (OK.includes(state)) return 'ok'
  if (WAIT.includes(state)) return 'wait'
  if (BAD.includes(state)) return 'bad'
  return 'neutral'
}

const HINTS: Record<string, string> = {
  PENDIENTE: 'Paga antes de que venza la reserva para confirmar tus sillas.',
  PAGADA: 'Compra confirmada. Tus tiquetes están activos.',
  EXPIRADA: 'La reserva venció y las sillas fueron liberadas.',
  RECHAZADA: 'La reserva se cerró y las sillas fueron liberadas.',
  CANCELADA: 'Esta compra fue cancelada.',
}

/** Texto corto que explica qué significa el estado de la compra. */
export const orderHint = (state: string) => HINTS[state] ?? ''

/** Una reserva pendiente cuyo tiempo se agotó se muestra como EXPIRADA. */
export const effectiveOrderState = (state: string, remainingSeconds: number) =>
  state === 'PENDIENTE' && remainingSeconds <= 0 ? 'EXPIRADA' : state

/** Solo se puede pagar o abandonar una reserva que sigue pendiente y vigente. */
export const canPayOrder = (state: string, remainingSeconds: number) =>
  state === 'PENDIENTE' && remainingSeconds > 0

/** Solo se cancela un tiquete activo cuyo viaje todavía no ha salido. */
export const canCancelTicket = (
  ticketState: string,
  departure: number,
  now: number,
) => ticketState === 'ACTIVO' && departure > now
/* ---------- Mensajes de las acciones (pagar, abandonar, cancelar) ---------- */

export type ActionKind = 'pay' | 'abandon' | 'cancel'

export type ActionNotice = {
  text: string
  /** Si es true, la pantalla ofrece «Volver a buscar el viaje». */
  searchAgain: boolean
}

/** Qué acción se está ejecutando según la ruta del backend. */
export function actionKind(path: string): ActionKind {
  if (path.includes('/abandonar')) return 'abandon'
  if (path.includes('/cancelar')) return 'cancel'
  return 'pay'
}

/** Mensaje para un error de la API (410 vencida, 409 ya pagada, otros: el del backend). */
export function describeActionError(
  kind: ActionKind,
  status: number | undefined,
  message: string,
  orderState?: string,
): ActionNotice {
  if (status === 0) {
    return {
      text: 'No se pudo conectar con el servidor. Revisa tu conexión e intenta de nuevo.',
      searchAgain: false,
    }
  }

  if (kind === 'cancel' && status === 402) {
    return {
      text: 'La pasarela rechazó el reembolso, por eso el tiquete no se canceló. Intenta de nuevo en unos minutos.',
      searchAgain: false,
    }
  }
  if (status === 410) {
    return {
      text: 'La reserva venció y las sillas fueron liberadas. Vuelve a buscar el viaje para reservar de nuevo.',
      searchAgain: true,
    }
  }

  if (kind === 'pay' && status === 409) {
    if (orderState === 'PAGADA') {
      return { text: 'Esta compra ya fue pagada.', searchAgain: false }
    }

    if (orderState === 'EXPIRADA') {
      return {
        text: 'La reserva venció y las sillas fueron liberadas. Vuelve a buscar el viaje para reservar de nuevo.',
        searchAgain: true,
      }
    }
  }

  return { text: message, searchAgain: false }
}

/** Tras «abandonar»: null si quedó cerrada (RECHAZADA), si no, un aviso. */
export function abandonNotice(resultState: string): string | null {
  if (resultState === 'RECHAZADA') return null

  if (resultState === 'PAGADA') {
    return 'Esta compra ya fue pagada, por eso no se puede abandonar.'
  }

  return 'No se pudo abandonar la reserva porque ya no está pendiente.'
}

/** Respuesta del backend al cancelar un tiquete (no se calcula en el cliente). */
export type CancellationResult = {
  monto_reembolso: number | string
  porcentaje_reembolso: number
}

export function cancellationNotice(result: CancellationResult): string {
  const amount = Number(result.monto_reembolso)

  if (!amount) {
    return `Tiquete cancelado. Esta cancelación no genera reembolso (${result.porcentaje_reembolso}%).`
  }

  return `Tiquete cancelado. Reembolso aprobado del ${result.porcentaje_reembolso}%: ${money(amount)}.`
}

/** Aviso para la estimación cuando el backend indica que no hay reembolso. */
export function refundQuoteNote(quote: CancellationResult): string | null {
  return Number(quote.monto_reembolso) ? null : 'Si cancelas ahora no recibirás reembolso.'
}