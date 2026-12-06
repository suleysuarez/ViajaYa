import { describe, expect, it } from 'vitest'
import { ApiError } from '../services/api'
import { NETWORK_ERROR, apiErrorMessage, translateIssue } from './errors'

describe('translateIssue: mensajes de validación del backend en español', () => {
  it.each([
    ['String should have at most 15 characters', 'Máximo 15 caracteres.'],
    ['String should have at least 3 characters', 'Mínimo 3 caracteres.'],
    ['String should have at least 1 character', 'Este campo es obligatorio.'],
    ['Field required', 'Este campo es obligatorio.'],
    ["String should match pattern '^[0-9]{1,10}$'", 'El formato no es válido.'],
    ["Input should be 'CC', 'TI', 'CE' or 'PA'", 'El valor no es válido.'],
  ])('%s', (input, expected) => {
    expect(translateIssue(input)).toBe(expected)
  })

  it('conserva los mensajes que ya vienen en español', () => {
    expect(translateIssue('Revisa los datos enviados.')).toBe('Revisa los datos enviados.')
  })

  it('un texto técnico desconocido se vuelve un mensaje genérico', () => {
    expect(translateIssue('Value error, algo raro')).toBe('El dato no es válido.')
  })
})

describe('apiErrorMessage', () => {
  const err = (status: number, message = 'texto del servidor', code?: string) =>
    new ApiError(message, status, {}, code)

  it('un error que no es de la API usa el texto de respaldo', () => {
    expect(apiErrorMessage(new Error('boom'), 'respaldo')).toBe('respaldo')
    expect(apiErrorMessage('x', 'respaldo')).toBe('respaldo')
  })

  it('sin conexión (estado 0)', () => {
    expect(apiErrorMessage(err(0), 'respaldo')).toBe(NETWORK_ERROR)
  })

  it('sesión vencida (401) y sin permiso (403)', () => {
    expect(apiErrorMessage(err(401), 'r')).toMatch(/sesión venció/)
    expect(apiErrorMessage(err(403), 'r')).toMatch(/permiso/)
  })

  it('reserva vencida (410)', () => {
    expect(apiErrorMessage(err(410), 'r')).toMatch(/reserva venció/)
  })

  it('silla tomada por otra persona (409 SillaOcupada)', () => {
    expect(apiErrorMessage(err(409, 'x', 'SillaOcupada'), 'r')).toMatch(/otra persona/)
  })

  it('conflicto genérico de integridad (409)', () => {
    const generic = 'La operación entra en conflicto con otro registro.'
    expect(apiErrorMessage(err(409, generic, 'ConflictoDeDatos'), 'r')).toMatch(/ya están registrados/)
  })

  it('un 409 con explicación propia conserva su mensaje', () => {
    const own = 'Ya tienes 3 compras pendientes de pago.'
    expect(apiErrorMessage(err(409, own, 'ConflictoDeDatos'), 'r')).toBe(own)
  })

  it('límite de pasajeros (422)', () => {
    expect(apiErrorMessage(err(422, 'x', 'LimitePasajeros'), 'r')).toMatch(/de 1 a 5 sillas/)
  })

  it('límite de consultas (429) conserva el mensaje con la espera', () => {
    expect(apiErrorMessage(err(429, 'Demasiadas consultas. Intenta en 5 min.'), 'r')).toBe(
      'Demasiadas consultas. Intenta en 5 min.',
    )
  })

  it('fallos del servidor (5xx)', () => {
    expect(apiErrorMessage(err(500), 'r')).toMatch(/no está disponible/)
    expect(apiErrorMessage(err(503), 'r')).toMatch(/no está disponible/)
  })
})