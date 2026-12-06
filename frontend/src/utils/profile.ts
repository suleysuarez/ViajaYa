/* =============================================================================
   Reglas del perfil del cliente (B2) y resúmenes para la pantalla de perfil.
   El backend (PATCH /acceso/me) solo limita la longitud (15) del teléfono y del
   documento y exige que el documento sea único; el resto de las reglas se
   validan aquí para dar un mensaje por campo antes de enviar.
   ============================================================================= */

import { categoryLabel } from './purchase'
import { colombiaTime, money } from './format'

export type FieldErrors = Record<string, string>

export type ProfileValues = {
  telefono: string
  tipo_documento: string
  num_documento: string
}
/** Límite del backend para teléfono y número de documento. */
export const BACKEND_MAX_LENGTH = 15

export const DOCUMENT_TYPES = [
  { value: 'CC', label: 'Cédula de ciudadanía' },
  { value: 'TI', label: 'Tarjeta de identidad' },
  { value: 'CE', label: 'Cédula de extranjería' },
  { value: 'PA', label: 'Pasaporte' },
] as const

/** Largo permitido del número de documento según su tipo. */
const DOCUMENT_RULES: Record<string, { min: number; max: number; digits: boolean; label: string }> = {
  CC: { min: 6, max: 10, digits: true, label: 'cédula de ciudadanía' },
  TI: { min: 10, max: 11, digits: true, label: 'tarjeta de identidad' },
  CE: { min: 6, max: 10, digits: true, label: 'cédula de extranjería' },
  PA: { min: 5, max: 15, digits: false, label: 'pasaporte' },
}

/** Quita espacios y guiones para validar y enviar el teléfono. */
export const cleanPhone = (value: string) => value.replace(/[\s-]/g, '')

export function validatePhone(value: string): string {
  const phone = cleanPhone(value)

  if (!phone) return ''
  if (phone.length > 15) return 'El teléfono admite máximo 15 caracteres.'
  if (!/^\+?[0-9]{7,}$/.test(phone)) {
    return 'Escribe un teléfono válido: solo números (de 7 a 15 dígitos), con + opcional al inicio.'
  }

  return ''
}

export function validateDocument(type: string, number: string): FieldErrors {
  const errors: FieldErrors = {}
  const value = number.trim()

  if (!type && !value) return errors

  if (!type) {
    errors.tipo_documento = 'Selecciona el tipo de documento.'
    return errors
  }

  const rule = DOCUMENT_RULES[type]

  if (!rule) {
    errors.tipo_documento = 'Selecciona un tipo de documento válido.'
    return errors
  }

  if (!value) {
    errors.num_documento = 'Escribe el número de documento.'
  } else if (rule.digits && !/^[0-9]+$/.test(value)) {
    errors.num_documento = 'El documento debe tener solo números, sin puntos ni espacios.'
  } else if (!rule.digits && !/^[A-Za-z0-9]+$/.test(value)) {
    errors.num_documento = 'El pasaporte solo admite letras y números.'
  } else if (value.length < rule.min || value.length > rule.max) {
    errors.num_documento =
      rule.min === rule.max
        ? `La ${rule.label} debe tener ${rule.min} caracteres.`
        : `La ${rule.label} debe tener entre ${rule.min} y ${rule.max} caracteres.`
  }

  return errors
}

/** Errores por campo: clave = nombre del campo del formulario. */
export function validateProfile(values: ProfileValues): FieldErrors {
  const errors = validateDocument(values.tipo_documento, values.num_documento)
  const phone = validatePhone(values.telefono)

  if (phone) errors.telefono = phone

  return errors
}

/** Cuerpo del PATCH: valores limpios; vacío se envía como null para borrar el dato. */
export function profilePayload(values: ProfileValues) {
  return {
    telefono: cleanPhone(values.telefono) || null,
    tipo_documento: values.tipo_documento || null,
    num_documento: values.num_documento.trim().toUpperCase() || null,
  }
}

/* ---------- Puntos ---------- */

/** El saldo de puntos nunca se muestra negativo. */
export const safePoints = (value: number | null | undefined) =>
  Math.max(0, Math.trunc(Number(value) || 0))

/* ---------- Viajes y tiquetes ---------- */

export type ProfileTicket = {
  id_tiquete: number
  codigo: string
  origen: string
  destino: string
  salida: string
  nombre_pasajero: string
  numero_silla: number
  estado: string
  clase_pasaje?: string | null
  recargo_aplicado?: number | string | null
}

export type ProfileOrder = {
  id_compra: number
  estado: string
  total: number | string
  puntos_ganados: number
  fecha_expiracion: string
  tiquetes: ProfileTicket[]
}

/** «Silla 12 · Preferencial · recargo $5.000» o «Silla 3 · Normal · sin recargo». */
export function seatSummary(ticket: ProfileTicket): string {
  const surcharge = Number(ticket.recargo_aplicado) || 0

  return [
    `Silla ${ticket.numero_silla}`,
    categoryLabel(ticket.clase_pasaje ?? undefined),
    surcharge > 0 ? `recargo ${money(surcharge)}` : 'sin recargo',
  ].join(' · ')
}

/** Tiquetes activos cuyo viaje aún no sale, del más próximo al más lejano. */
export function upcomingTickets(orders: ProfileOrder[], now: number) {
  return orders
    .flatMap((order) =>
      order.tiquetes
        .filter((t) => t.estado === 'ACTIVO' && colombiaTime(t.salida) > now)
        .map((ticket) => ({ order, ticket })),
    )
    .sort((a, b) => colombiaTime(a.ticket.salida) - colombiaTime(b.ticket.salida))
}

/** Reservas pendientes de pago que todavía no vencen. */
export const pendingOrders = (orders: ProfileOrder[], now: number) =>
  orders.filter(
    (o) => o.estado === 'PENDIENTE' && colombiaTime(o.fecha_expiracion) > now,
  )

/** Compras que ya no están pendientes (o cuya reserva venció), la más reciente primero. */
export const historyOrders = (orders: ProfileOrder[], now: number) =>
  orders.filter(
    (o) => !(o.estado === 'PENDIENTE' && colombiaTime(o.fecha_expiracion) > now),
  )

/** Texto del efecto de una compra sobre los puntos. */
export function pointsNote(order: ProfileOrder): string {
  const cancelled = order.tiquetes.filter((t) => t.estado === 'CANCELADO').length
  const points = safePoints(order.puntos_ganados)

  if (order.estado !== 'PAGADA') return ''

  const base = `+${points} ${points === 1 ? 'punto' : 'puntos'}`

  return cancelled
    ? `${base} (ajustado por ${cancelled} ${cancelled === 1 ? 'tiquete cancelado' : 'tiquetes cancelados'})`
    : base
}
