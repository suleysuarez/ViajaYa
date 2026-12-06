/* =============================================================================
   Mensajes de error de la API para mostrar al cliente.
   El backend responde con { codigo, mensaje, detalle }. Aquí se traducen los
   mensajes técnicos (por ejemplo, los de validación de pydantic, que vienen en
   inglés) y se eligen textos claros según el estado HTTP.
   ============================================================================= */

/** Texto cuando no hay conexión con el servidor. */
export const NETWORK_ERROR =
  'No se pudo conectar con el servidor. Revisa tu conexión e intenta de nuevo.'

/** Mensaje genérico que el backend envía ante un conflicto de integridad. */
const GENERIC_CONFLICT = 'La operación entra en conflicto con otro registro.'

/** Traduce un mensaje de validación del backend (pydantic) a español. */
export function translateIssue(message: string): string {
  const text = message.trim()

  const most = /at most (\d+) character/i.exec(text)
  if (most) return `Máximo ${most[1]} caracteres.`

  const least = /at least (\d+) character/i.exec(text)
  if (least) {
    return Number(least[1]) <= 1
      ? 'Este campo es obligatorio.'
      : `Mínimo ${least[1]} caracteres.`
  }

  if (/field required|missing/i.test(text)) return 'Este campo es obligatorio.'
  if (/match pattern/i.test(text)) return 'El formato no es válido.'
  if (/should be|valid (integer|number|string)/i.test(text)) return 'El valor no es válido.'
  if (/at most (\d+) item/i.test(text)) return 'Hay demasiados elementos.'
  if (/at least (\d+) item/i.test(text)) return 'Falta al menos un elemento.'

  // Sin una regla conocida: si parece un texto técnico en inglés, uno genérico
  // (los mensajes propios del backend ya vienen en español y se conservan).
  return /\b(should|must|input|string|value)\b/i.test(text) ? 'El dato no es válido.' : text
}

type ApiErrorLike = Error & { status: number; code?: string }

/** Reconoce un ApiError sin importar services/api (evita una dependencia circular). */
const isApiError = (error: unknown): error is ApiErrorLike =>
  error instanceof Error && typeof (error as { status?: unknown }).status === 'number'

/**
 * Mensaje claro para el cliente según el error recibido.
 * `fallback` se usa cuando el error no es de la API (por ejemplo, un fallo de código).
 */
export function apiErrorMessage(error: unknown, fallback: string): string {
  if (!isApiError(error)) return fallback

  const { status, code, message } = error

  if (status === 0) return NETWORK_ERROR
  if (status === 401) return 'Tu sesión venció. Inicia sesión de nuevo para continuar.'
  if (status === 403) return 'No tienes permiso para realizar esta acción.'
  if (status === 410) return 'La reserva venció. Vuelve a elegir tus sillas.'
  if (status === 422 && code === 'LimitePasajeros') {
    return 'Puedes reservar de 1 a 5 sillas por compra.'
  }
  if (status === 409 && code === 'SillaOcupada') {
    return 'Alguna de las sillas ya fue tomada por otra persona. Revisa la disponibilidad y elige otra.'
  }
  // Solo el texto genérico de integridad se reemplaza: los demás conflictos (por
  // ejemplo, el límite de compras pendientes) ya traen una explicación propia.
  if (status === 409 && code === 'ConflictoDeDatos' && message === GENERIC_CONFLICT) {
    return 'Esos datos ya están registrados o entran en conflicto con otro registro.'
  }
  if (status >= 500) {
    return 'El servicio no está disponible en este momento. Intenta de nuevo en unos minutos.'
  }

  return message || fallback
}