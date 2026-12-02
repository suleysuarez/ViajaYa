/* =============================================================================
   Reglas de la compra de tiquetes (única fuente para el frontend).
   Reflejan el backend (backend/app/schemas/venta/reserva_silla.py):
     - Reserva: de 1 a 5 pasajeros.
     - Pasajero: nombre de 1 a 100 caracteres (sin espacios sobrantes) y
       documento numérico de 1 a 10 dígitos  (^[0-9]{1,10}$).
   Las categorías de silla NO se definen aquí: llegan del backend con cada silla
   (ESTANDAR | PREFERENCIAL) y solo se traducen a un texto para mostrar.
   ============================================================================= */

import type { Seat, Trip } from '../types/travel'

export const MAX_SEATS = 5
export const NAME_MAX = 100
export const DOCUMENT_MAX = 10
export const DOCUMENT_PATTERN = /^[0-9]{1,10}$/

export type PassengerInput = { name: string; document: string }

/** Quita los espacios sobrantes, igual que el backend con el nombre. */
export function cleanPassenger(p: PassengerInput): PassengerInput {
  return { name: p.name.trim(), document: p.document.trim() }
}

/** Devuelve el motivo del error o '' si los datos son válidos. */
export function validatePassenger(p: PassengerInput): string {
  const { name, document } = cleanPassenger(p)

  if (!name) return 'Escribe el nombre del pasajero.'
  if (name.length > NAME_MAX) {
    return `El nombre admite máximo ${NAME_MAX} caracteres.`
  }
  if (!document) return 'Escribe el documento del pasajero.'
  if (!DOCUMENT_PATTERN.test(document)) {
    return `El documento debe tener solo números (de 1 a ${DOCUMENT_MAX} dígitos).`
  }

  return ''
}

/* ---------- Categorías de silla (vienen del backend) ---------- */

const LABELS: Record<string, string> = {
  ESTANDAR: 'Normal',
  PREFERENCIAL: 'Preferencial',
}

/** Texto para mostrar de una categoría que entrega el backend. */
export function categoryLabel(raw: string | undefined): string {
  if (!raw) return LABELS.ESTANDAR
  const key = raw.trim().toUpperCase()
  if (LABELS[key]) return LABELS[key]

  const text = raw.trim().toLowerCase().replace(/_/g, ' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** Una silla es preferencial si el backend la clasifica así. */
export function isPreferential(seat: Seat): boolean {
  return seat.category
    ? seat.category.trim().toUpperCase() === 'PREFERENCIAL'
    : seat.premium
}

export type SeatCategory = {
  key: string
  label: string
  surcharge: number
  count: number
}

/** Categorías presentes en las sillas del viaje, tal como las envió el backend. */
export function seatCategories(seats: Seat[]): SeatCategory[] {
  const map = new Map<string, SeatCategory>()

  for (const s of seats) {
    const key = (s.category || (s.premium ? 'PREFERENCIAL' : 'ESTANDAR'))
      .trim()
      .toUpperCase()
    const found = map.get(key)

    if (found) found.count += 1
    else {
      map.set(key, {
        key,
        label: categoryLabel(key),
        surcharge: s.surcharge,
        count: 1,
      })
    }
  }

  return [...map.values()].sort((a, b) => a.surcharge - b.surcharge)
}

/** Precio de una silla = precio del viaje + recargo de la silla. */
export const seatPrice = (trip: Pick<Trip, 'price'>, seat: Pick<Seat, 'surcharge'>) =>
  trip.price + seat.surcharge

/* ---------- Selección de sillas ---------- */

/** Agrega o quita una silla respetando el máximo por compra. */
export function toggleSeatId(
  selected: number[],
  id: number,
  max = MAX_SEATS,
): number[] {
  if (selected.includes(id)) return selected.filter((x) => x !== id)
  if (selected.length >= max) return selected
  return [...selected, id]
}

/** Deja solo las sillas elegidas que siguen libres en la lista del backend. */
export function keepAvailable(selected: number[], seats: Seat[]): number[] {
  return selected.filter((id) =>
    seats.some((s) => s.id === id && s.state === 'Libre'),
  )
}

/* ---------- Pasos de la compra ---------- */

/**
 * Paso que debe mostrar el indicador.
 *  1 · Selecciona tu viaje  → mientras no haya un viaje elegido con sillas cargadas.
 *  2 · Elige tu silla       → viaje elegido; se vuelve aquí si se cambian o se pierden las sillas.
 *  3 · Confirma y paga      → con sillas válidas pidiendo los datos, o con la reserva creada.
 */
export function purchaseProgress(s: {
  tripChosen: boolean
  seatsLoaded: boolean
  selectedCount: number
  confirming: boolean
  reserved: boolean
}): 1 | 2 | 3 {
  if (s.reserved) return 3
  if (!s.tripChosen || !s.seatsLoaded) return 1
  if (s.confirming && s.selectedCount > 0) return 3
  return 2
}