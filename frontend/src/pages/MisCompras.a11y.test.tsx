// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { MisCompras } from './MisCompras'
import { accessibilityViolations, describeViolations } from '../test-utils/axe'

const mocks = vi.hoisted(() => ({ apiRequest: vi.fn(), downloadPurchaseReceipt: vi.fn() }))

vi.mock('../services/api', () => {
  class ApiError extends Error {
    status: number
    constructor(message: string, status: number) {
      super(message)
      this.status = status
    }
  }

  return { apiRequest: mocks.apiRequest, downloadPurchaseReceipt: mocks.downloadPurchaseReceipt, ApiError, travelApi: { search: vi.fn(), seats: vi.fn(), cities: vi.fn() } }
})

// El flujo de compra tiene sus propias pruebas; aquí solo se prueba el historial.
vi.mock('../components/PurchaseFlow', () => ({ PurchaseFlow: () => null }))

const token = async () => 'jwt'
const future = '2099-01-10T08:00:00'

const ticket = (over = {}) => ({
  id_tiquete: 9,
  codigo: 'TK9',
  origen: 'Cúcuta',
  destino: 'Pamplona',
  salida: future,
  nombre_pasajero: 'Ana Pérez',
  numero_silla: 3,
  estado: 'ACTIVO',
  valor: 30000,
  ...over,
})

const order = (over = {}) => ({
  id_compra: 1,
  estado: 'PAGADA',
  total: 30000,
  fecha_expiracion: future,
  pagos: [],
  tiquetes: [ticket()],
  ...over,
})

const allStates = () => [
  order({ id_compra: 1, estado: 'PAGADA' }),
  order({ id_compra: 2, estado: 'EXPIRADA', tiquetes: [ticket({ id_tiquete: 20, codigo: 'TK20', estado: 'ANULADO' })] }),
  order({ id_compra: 3, estado: 'RECHAZADA', tiquetes: [ticket({ id_tiquete: 30, codigo: 'TK30', estado: 'ANULADO' })] }),
  order({ id_compra: 4, estado: 'PENDIENTE', tiquetes: [ticket({ id_tiquete: 40, codigo: 'TK40', estado: 'PENDIENTE' })] }),
  order({ id_compra: 5, estado: 'PENDIENTE', tiquetes: [ticket({ id_tiquete: 50, codigo: 'TK50', estado: 'PENDIENTE' })] }),
]

function backend(orders: unknown[], failWith?: Error) {
  mocks.apiRequest.mockImplementation(async (path: string) => {
    if (failWith && path.startsWith('/venta/mis-compras')) throw failWith
    if (path.startsWith('/venta/mis-compras')) return orders
    if (path.includes('reembolso-estimado')) return { monto_reembolso: '45000.00', porcentaje_reembolso: 90 }
    return {}
  })
}

beforeEach(() => {
  mocks.apiRequest.mockReset()
})
afterEach(cleanup)

describe('Mis viajes · accesibilidad automática (axe)', () => {
  it('el historial con los 4 estados de compra no tiene violaciones', async () => {
    backend(allStates())
    render(<MisCompras token={token} selected={false} />)
    await screen.findByText('Compra confirmada. Tus tiquetes están activos.')

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('con el reembolso a confirmar no tiene violaciones', async () => {
    backend([order()])
    render(<MisCompras token={token} selected={false} />)
    fireEvent.click(await screen.findByRole('button', { name: /Cancelar tiquete/ }))
    await screen.findByText(/Reembolso del 90%/)

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('sin compras, cargando y con error no tiene violaciones', async () => {
    backend([])
    render(<MisCompras token={token} selected={false} />)
    await screen.findByText(/Aún no tienes compras|no tienes compras|Sin compras/i)
    expect(await accessibilityViolations(), 'vacío').toEqual([])
    cleanup()

    backend([], Object.assign(new Error('El servicio no responde.'), { status: 500 }))
    render(<MisCompras token={token} selected={false} />)
    await screen.findByText(/no responde|no está disponible|No se pudo/i)
    expect(await accessibilityViolations(), 'error').toEqual([])
  })
})

describe('Mis viajes · teclado, etiquetas y mensajes', () => {
  it('con varias reservas pendientes, cada botón dice a qué compra pertenece', async () => {
    backend(allStates())
    render(<MisCompras token={token} selected={false} />)

    expect(await screen.findByRole('button', { name: 'Completar pago de la compra 4' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Completar pago de la compra 5' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Abandonar reserva de la compra 4' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Abandonar reserva de la compra 5' })).toBeInTheDocument()
  })

  it('cada botón de cancelar nombra el tiquete y la silla', async () => {
    backend([
      order({ tiquetes: [ticket(), ticket({ id_tiquete: 10, codigo: 'TK10', numero_silla: 4, nombre_pasajero: 'Luis Gómez' })] }),
    ])
    render(<MisCompras token={token} selected={false} />)

    expect(await screen.findByRole('button', { name: 'Cancelar tiquete TK9, silla 3' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Cancelar tiquete TK10, silla 4' })).toBeInTheDocument()
  })

  it('el nombre accesible de los botones incluye el texto que se ve', async () => {
    backend(allStates())
    render(<MisCompras token={token} selected={false} />)
    await screen.findByText('Compra confirmada. Tus tiquetes están activos.')

    for (const button of screen.getAllByRole('button')) {
      const visible = (button.textContent ?? '').trim().toLowerCase()
      if (!visible) continue

      expect((button.getAttribute('aria-label') ?? visible).toLowerCase()).toContain(visible)
    }
  })

  it('los iconos de los botones se ocultan a los lectores de pantalla', async () => {
    backend([order()])
    render(<MisCompras token={token} selected={false} />)
    const button = await screen.findByRole('button', { name: /Cancelar tiquete/ })

    expect(button.querySelector('svg')).toHaveAttribute('aria-hidden', 'true')
  })

  it('los avisos de resultado se anuncian (estado y alerta)', async () => {
    mocks.apiRequest.mockImplementation(async (path: string, _t: unknown, method?: string) => {
      if (method === 'POST') throw Object.assign(new Error('Pago rechazado por la pasarela.'), { status: 402 })
      if (path.startsWith('/venta/mis-compras')) return [allStates()[3]]
      return {}
    })
    render(<MisCompras token={token} selected={false} />)

    fireEvent.click(await screen.findByRole('button', { name: 'Completar pago de la compra 4' }))
    fireEvent.change(screen.getByLabelText('Banco'), { target: { value: 'BANCOLOMBIA' } })
    fireEvent.change(screen.getByLabelText('Número de documento'), { target: { value: '123456789' } })
    fireEvent.change(screen.getByLabelText('Correo electrónico'), { target: { value: 'ana@example.com' } })
    fireEvent.click(screen.getByRole('button', { name: /Pagar ahora/ }))

    const notice = await screen.findByText(/Pago rechazado por la pasarela/)

    expect(notice.closest('[role="alert"], [role="status"]')).not.toBeNull()
  })

  it('el historial es una sección con nombre propio', async () => {
    backend([order()])
    render(<MisCompras token={token} selected={false} />)

    expect(await screen.findByRole('region', { name: /historial/i })).toBeInTheDocument()
  })
})