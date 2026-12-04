import { describe, expect, it } from 'vitest'
import {
  abandonNotice,
  actionKind,
  cancellationNotice,
  canCancelTicket,
  canPayOrder,
  describeActionError,
  effectiveOrderState,
  orderHint,
  refundQuoteNote,
  stateTone,
} from './orders'

describe('estados de compras y tiquetes', () => {
  it.each([
    ['PAGADA', 'ok'],
    ['ACTIVO', 'ok'],
    ['PENDIENTE', 'wait'],
    ['EXPIRADA', 'bad'],
    ['RECHAZADA', 'bad'],
    ['CANCELADA', 'bad'],
    ['CANCELADO', 'bad'],
    ['ANULADO', 'bad'],
    ['OTRO', 'neutral'],
  ])('el estado %s tiene el color %s', (state, tone) => {
    expect(stateTone(state)).toBe(tone)
  })

  it('cada estado de compra tiene un texto de ayuda', () => {
    for (const s of ['PENDIENTE', 'PAGADA', 'EXPIRADA', 'RECHAZADA', 'CANCELADA']) {
      expect(orderHint(s)).not.toBe('')
    }
    expect(orderHint('DESCONOCIDO')).toBe('')
  })

  it('una reserva pendiente sin tiempo se muestra como EXPIRADA', () => {
    expect(effectiveOrderState('PENDIENTE', 0)).toBe('EXPIRADA')
    expect(effectiveOrderState('PENDIENTE', 30)).toBe('PENDIENTE')
    expect(effectiveOrderState('PAGADA', 0)).toBe('PAGADA')
  })

  it('solo se paga una reserva pendiente y vigente', () => {
    expect(canPayOrder('PENDIENTE', 10)).toBe(true)
    expect(canPayOrder('PENDIENTE', 0)).toBe(false)
    for (const s of ['PAGADA', 'EXPIRADA', 'RECHAZADA', 'CANCELADA']) {
      expect(canPayOrder(s, 100)).toBe(false)
    }
  })

  it('solo se cancela un tiquete activo cuyo viaje no ha salido', () => {
    expect(canCancelTicket('ACTIVO', 2000, 1000)).toBe(true)
    expect(canCancelTicket('ACTIVO', 1000, 2000)).toBe(false)
    expect(canCancelTicket('CANCELADO', 2000, 1000)).toBe(false)
    expect(canCancelTicket('PENDIENTE', 2000, 1000)).toBe(false)
  })
})

describe('mensajes de las acciones', () => {
  it('reconoce la acción por la ruta', () => {
    expect(actionKind('/venta/compras/3/abandonar')).toBe('abandon')
    expect(actionKind('/venta/tiquetes/9/cancelar')).toBe('cancel')
    expect(actionKind('/venta/compras/3/pagos')).toBe('pay')
    expect(actionKind('/venta/pagos/4/simular-resultado')).toBe('pay')
  })

  it('410: reserva vencida ofrece volver a buscar', () => {
    const n = describeActionError('pay', 410, 'La reserva venció.')
    expect(n.searchAgain).toBe(true)
    expect(n.text).toMatch(/venció/)
  })

  it('409 al pagar una compra ya pagada', () => {
    const n = describeActionError('pay', 409, 'Compra cerrada.', 'PAGADA')
    expect(n).toEqual({ text: 'Esta compra ya fue pagada.', searchAgain: false })
  })

  it('409 al pagar una compra expirada ofrece volver a buscar', () => {
    const n = describeActionError('pay', 409, 'Compra cerrada.', 'EXPIRADA')
    expect(n.searchAgain).toBe(true)
  })

  it('409 sin saber el estado conserva el mensaje del backend', () => {
    const n = describeActionError('pay', 409, 'Resuelve el pago pendiente.')
    expect(n).toEqual({ text: 'Resuelve el pago pendiente.', searchAgain: false })
  })

  it('402 y otros errores conservan el mensaje del backend', () => {
    const n = describeActionError('pay', 402, 'Pago rechazado. Puedes reintentar.')
    expect(n).toEqual({ text: 'Pago rechazado. Puedes reintentar.', searchAgain: false })
  })

  it('abandonar: avisa solo si la compra no quedó cerrada', () => {
    expect(abandonNotice('RECHAZADA')).toBeNull()
    expect(abandonNotice('PAGADA')).toMatch(/ya fue pagada/)
    expect(abandonNotice('EXPIRADA')).toMatch(/ya no está pendiente/)
  })

  it('cancelación: muestra el porcentaje y el monto que devolvió el backend', () => {
    const text = cancellationNotice({ monto_reembolso: '45000.00', porcentaje_reembolso: 90 })
    expect(text).toMatch(/aprobado del 90%/)
    expect(text).toMatch(/45\.000/)
  })

  it('cancelación sin reembolso (0%)', () => {
    const text = cancellationNotice({ monto_reembolso: 0, porcentaje_reembolso: 0 })
    expect(text).toMatch(/0%/)
    expect(text).toMatch(/no genera reembolso/)
  })
  it('cancelación: la pasarela rechaza el reembolso (402)', () => {
    const n = describeActionError('cancel', 402, 'La pasarela rechazó el reembolso.')
    expect(n.text).toMatch(/pasarela rechazó el reembolso/)
    expect(n.searchAgain).toBe(false)
  })

  it('cancelación: conserva el mensaje del backend en un 409', () => {
    const n = describeActionError('cancel', 409, 'El viaje ya salió.')
    expect(n).toEqual({ text: 'El viaje ya salió.', searchAgain: false })
  })

  it('error de red (status 0): pide revisar la conexión', () => {
    const n = describeActionError('pay', 0, 'Failed to fetch')
    expect(n.text).toMatch(/conectar con el servidor/)
  })

  it('estimación: avisa solo cuando no hay reembolso', () => {
    expect(refundQuoteNote({ monto_reembolso: '0.00', porcentaje_reembolso: 0 })).toMatch(/no recibirás reembolso/)
    expect(refundQuoteNote({ monto_reembolso: '45000.00', porcentaje_reembolso: 90 })).toBeNull()
  })
})
