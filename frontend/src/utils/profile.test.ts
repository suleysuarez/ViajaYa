import { describe, expect, it } from 'vitest'
import {
  BACKEND_MAX_LENGTH,
  DOCUMENT_TYPES,
  cleanPhone,
  historyOrders,
  pendingOrders,
  pointsNote,
  profilePayload,
  safePoints,
  seatSummary,
  upcomingTickets,
  validateDocument,
  validatePhone,
  validateProfile,
  type ProfileOrder,
  type ProfileTicket,
} from './profile'

const ticket = (over: Partial<ProfileTicket> = {}): ProfileTicket => ({
  id_tiquete: 1,
  codigo: 'TK1',
  origen: 'Cúcuta',
  destino: 'Pamplona',
  salida: '2099-01-10T08:00:00',
  nombre_pasajero: 'Ana',
  numero_silla: 3,
  estado: 'ACTIVO',
  clase_pasaje: 'ESTANDAR',
  recargo_aplicado: '0.00',
  ...over,
})

const order = (over: Partial<ProfileOrder> = {}): ProfileOrder => ({
  id_compra: 1,
  estado: 'PAGADA',
  total: 30000,
  puntos_ganados: 3,
  fecha_expiracion: '2099-01-10T08:00:00',
  tiquetes: [ticket()],
  ...over,
})

describe('teléfono (B2)', () => {
  it('acepta vacío porque es opcional', () => {
    expect(validatePhone('')).toBe('')
  })

  it('acepta números con espacios, guiones y + inicial', () => {
    expect(validatePhone('300 123-4567')).toBe('')
    expect(validatePhone('+57 300 123 4567')).toBe('')
  })

  it('rechaza letras, pocos dígitos y más de 15 caracteres', () => {
    expect(validatePhone('abc12345')).toMatch(/solo números/)
    expect(validatePhone('12345')).toMatch(/solo números/)
    expect(validatePhone('1234567890123456')).toMatch(/máximo 15/)
  })

  it('limpia el teléfono antes de enviarlo', () => {
    expect(cleanPhone(' 300 123-4567 ')).toBe('3001234567')
  })
})

describe('documento (B2)', () => {
  it('sin tipo ni número no hay error', () => {
    expect(validateDocument('', '')).toEqual({})
  })

  it('pide el tipo si hay número y el número si hay tipo', () => {
    expect(validateDocument('', '123456')).toHaveProperty('tipo_documento')
    expect(validateDocument('CC', '')).toHaveProperty('num_documento')
  })

  it('cédula: solo números, de 6 a 10', () => {
    expect(validateDocument('CC', '1234567890')).toEqual({})
    expect(validateDocument('CC', '12345')).toHaveProperty('num_documento')
    expect(validateDocument('CC', '12345678901')).toHaveProperty('num_documento')
    expect(validateDocument('CC', '12.345.678').num_documento).toMatch(/solo números/)
  })

  it('tarjeta de identidad: 10 u 11 dígitos', () => {
    expect(validateDocument('TI', '1098765432')).toEqual({})
    expect(validateDocument('TI', '123456')).toHaveProperty('num_documento')
  })

  it('pasaporte: letras y números de 5 a 15', () => {
    expect(validateDocument('PA', 'AB123456')).toEqual({})
    expect(validateDocument('PA', 'AB 123')).toHaveProperty('num_documento')
  })

  it('un tipo desconocido es inválido', () => {
    expect(validateDocument('XX', '123456')).toHaveProperty('tipo_documento')
  })
})

describe('perfil completo', () => {
  it('reúne los errores por campo', () => {
    const errors = validateProfile({ telefono: 'abc', tipo_documento: 'CC', num_documento: '12' })
    expect(Object.keys(errors).sort()).toEqual(['num_documento', 'telefono'])
  })

  it('un perfil correcto no tiene errores', () => {
    expect(
      validateProfile({ telefono: '3001234567', tipo_documento: 'CC', num_documento: '1098765432' }),
    ).toEqual({})
  })

  it('el cuerpo enviado va limpio y los vacíos como null', () => {
    expect(
      profilePayload({ telefono: ' 300 123 4567 ', tipo_documento: 'PA', num_documento: ' ab123456 ' }),
    ).toEqual({ telefono: '3001234567', tipo_documento: 'PA', num_documento: 'AB123456' })

    expect(profilePayload({ telefono: '', tipo_documento: '', num_documento: '' })).toEqual({
      telefono: null,
      tipo_documento: null,
      num_documento: null,
    })
  })
})

describe('puntos', () => {
  it('nunca son negativos ni inválidos', () => {
    expect(safePoints(-5)).toBe(0)
    expect(safePoints(12.8)).toBe(12)
    expect(safePoints(undefined)).toBe(0)
    expect(safePoints(null)).toBe(0)
  })

  it('explica la variación de una compra pagada', () => {
    expect(pointsNote(order())).toBe('+3 puntos')
    expect(pointsNote(order({ puntos_ganados: 1 }))).toBe('+1 punto')
    expect(
      pointsNote(order({ tiquetes: [ticket(), ticket({ id_tiquete: 2, estado: 'CANCELADO' })] })),
    ).toBe('+3 puntos (ajustado por 1 tiquete cancelado)')
  })

  it('una compra que no está pagada no suma puntos', () => {
    expect(pointsNote(order({ estado: 'RECHAZADA' }))).toBe('')
  })
})

describe('resumen de viajes', () => {
  const now = Date.parse('2026-12-04T12:00:00-05:00')

  it('resume categoría y recargo de la silla', () => {
    expect(seatSummary(ticket())).toBe('Silla 3 · Normal · sin recargo')
    expect(
      seatSummary(ticket({ numero_silla: 12, clase_pasaje: 'PREFERENCIAL', recargo_aplicado: '5000.00' })),
    ).toMatch(/Silla 12 · Preferencial · recargo \$\s?5\.000/)
  })

  it('los próximos viajes son los tiquetes activos futuros, el más cercano primero', () => {
    const orders = [
      order({
        tiquetes: [
          ticket({ id_tiquete: 1, salida: '2099-03-01T08:00:00' }),
          ticket({ id_tiquete: 2, salida: '2099-02-01T08:00:00' }),
          ticket({ id_tiquete: 3, salida: '2000-01-01T08:00:00' }),
          ticket({ id_tiquete: 4, estado: 'CANCELADO' }),
        ],
      }),
    ]

    expect(upcomingTickets(orders, now).map((x) => x.ticket.id_tiquete)).toEqual([2, 1])
  })

  it('separa reservas pendientes vigentes del historial', () => {
    const orders = [
      order({ id_compra: 1, estado: 'PENDIENTE' }),
      order({ id_compra: 2, estado: 'PENDIENTE', fecha_expiracion: '2000-01-01T08:00:00' }),
      order({ id_compra: 3, estado: 'PAGADA' }),
    ]

    expect(pendingOrders(orders, now).map((o) => o.id_compra)).toEqual([1])
    expect(historyOrders(orders, now).map((o) => o.id_compra)).toEqual([2, 3])
  })
})

/* El backend (schemas/acceso/usuario.py) acepta: teléfono y documento de hasta 15
   caracteres, y tipo CC, TI, CE o PA. El formulario nunca debe dejar pasar algo
   que el backend rechazaría. */
describe('Reglas del perfil frente al backend', () => {
  const BACKEND_TYPES = ['CC', 'TI', 'CE', 'PA']

  it('ofrece exactamente los tipos de documento que acepta el backend', () => {
    expect(DOCUMENT_TYPES.map((t) => t.value)).toEqual(BACKEND_TYPES)
  })

  it('el límite de longitud es el del backend', () => {
    expect(BACKEND_MAX_LENGTH).toBe(15)
  })

  it('el teléfono admite hasta 15 caracteres y rechaza 16', () => {
    expect(validatePhone('1'.repeat(15))).toBe('')
    expect(validatePhone('1'.repeat(16))).toMatch(/máximo 15/)
  })

  it('el documento nunca pasa de 15 caracteres', () => {
    expect(validateDocument('PA', 'A'.repeat(15))).toEqual({})
    expect(validateDocument('PA', 'A'.repeat(16)).num_documento).toBeTruthy()
  })

  it('rechaza un tipo de documento que el backend no conoce', () => {
    expect(validateDocument('XX', '123456').tipo_documento).toBeTruthy()
  })

  it('todo lo que el formulario deja pasar cabe en lo que el backend acepta', () => {
    const samples = [
      { telefono: '300 123 4567', tipo_documento: 'CC', num_documento: '1234567890' },
      { telefono: '+57 300-123-4567', tipo_documento: 'CE', num_documento: '123456' },
      { telefono: '', tipo_documento: 'PA', num_documento: 'ab123456789012c' },
      { telefono: '3001234', tipo_documento: 'TI', num_documento: '10987654321' },
      { telefono: '+573001234567890', tipo_documento: '', num_documento: '' },
      { telefono: '12345678901234567890', tipo_documento: 'CC', num_documento: '99999999999999999999' },
      { telefono: '300 123 4567 ext 9', tipo_documento: 'ZZ', num_documento: 'x' },
    ]

    for (const values of samples) {
      if (Object.keys(validateProfile(values)).length) continue

      const body = profilePayload(values)

      expect((body.telefono ?? '').length).toBeLessThanOrEqual(BACKEND_MAX_LENGTH)
      expect((body.num_documento ?? '').length).toBeLessThanOrEqual(BACKEND_MAX_LENGTH)
      expect(body.tipo_documento === null || BACKEND_TYPES.includes(body.tipo_documento)).toBe(true)
    }
  })

  it('los espacios y guiones del teléfono no cuentan para el límite', () => {
    const body = profilePayload({ telefono: '+57 300-123-4567', tipo_documento: '', num_documento: '' })

    expect(body.telefono).toBe('+573001234567')
    expect(validatePhone('+57 300-123-4567')).toBe('')
  })
})