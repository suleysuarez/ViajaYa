import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { validateAdminForm } from './adminValidation'

describe('Validaciones administrativas M2/M3', () => {
  // Reloj fijo: las fechas de salida de estas pruebas deben seguir siendo futuras.
  beforeEach(() => {
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-12-01T12:00:00-05:00'))
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('acepta una ruta valida', () => {
    expect(validateAdminForm({
      origen: 'Pamplona',
      destino: 'Cucuta',
      distancia_km: '75',
      duracion_estimada_min: '120',
      precio_base: '25000',
    })).toEqual({})
  })

  it('rechaza origen y destino iguales', () => {
    expect(validateAdminForm({
      origen: 'Pamplona',
      destino: ' PAMPLONA ',
    }).destino).toBeDefined()
  })

  it('rechaza una placa incorrecta', () => {
    expect(validateAdminForm({
      placa: 'ABC12',
    }).placa).toBeDefined()
  })

  it('acepta una placa valida', () => {
    expect(validateAdminForm({
      placa: 'ABC123',
    })).toEqual({})
  })

  it.each(['0', '256', '-1', '2.5'])(
    'rechaza capacidad incorrecta: %s',
    (capacidad) => {
      expect(validateAdminForm({ capacidad }).capacidad)
        .toBeDefined()
    },
  )

  it.each(['1', '255'])(
    'acepta capacidad limite: %s',
    (capacidad) => {
      expect(validateAdminForm({ capacidad })).toEqual({})
    },
  )

  it('rechaza documentos demasiado largos', () => {
    expect(validateAdminForm({
      documento: '1234567890123456',
    }).documento).toBeDefined()
  })

  it('rechaza licencias vacias', () => {
    expect(validateAdminForm({
      licencia: ' ',
    }).licencia).toBeDefined()
  })

  it('rechaza precios negativos', () => {
    expect(validateAdminForm({
      precio_base: '-1000',
    }).precio_base).toBeDefined()
  })

  it('rechaza un viaje con precio cero', () => {
    expect(validateAdminForm({
      precio: '0',
    }).precio).toBeDefined()
  })

  it('rechaza una llegada anterior a la salida', () => {
    expect(validateAdminForm({
      fecha_salida: '2026-12-10',
      hora_salida: '10:00',
      fecha_llegada_estimada: '2026-12-10T09:00',
    }).fecha_llegada_estimada).toBeDefined()
  })

  it('acepta un viaje que termina al dia siguiente', () => {
    expect(validateAdminForm({
      fecha_salida: '2026-12-10',
      hora_salida: '23:00',
      fecha_llegada_estimada: '2026-12-11T02:00',
      precio: '35000',
    })).toEqual({})
  })
})

describe('Limites monetarios M2', () => {
  it.each(['precio_base', 'precio', 'recargo'])(
    'rechaza importes superiores al limite: %s',
    (key) => {
      expect(validateAdminForm({
        [key]: '100000000',
      })[key]).toBeDefined()
    },
  )

  it.each(['precio_base', 'precio', 'recargo'])(
    'acepta el importe maximo permitido: %s',
    (key) => {
      expect(validateAdminForm({
        [key]: '99999999.99',
      })).toEqual({})
    },
  )

  it('rechaza importes con mas de dos decimales', () => {
    expect(validateAdminForm({
      precio: '25000.123',
    }).precio).toBeDefined()
  })
})


describe('Departure date regression', () => {
  it('rejects departures in the past', () => {
    const errors = validateAdminForm({
      fecha_salida: '2020-01-01',
      hora_salida: '08:00',
      fecha_llegada_estimada: '2020-01-01T10:00',
    })

    expect(errors.fecha_salida).toBeDefined()
  })
})
