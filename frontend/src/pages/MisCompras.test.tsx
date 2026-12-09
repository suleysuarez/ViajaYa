// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { MisCompras } from './MisCompras'

const mocks = vi.hoisted(() => ({
  apiRequest: vi.fn(),
  downloadPurchaseReceipt: vi.fn(),
}))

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

import { ApiError } from '../services/api'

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

/** Responde el historial con lo que haya en `state.orders` y registra los POST. */
function backend(state: { orders: unknown[] }, post: (path: string) => unknown = (path) =>
  path.includes('/pagos') ? { id_pago: 77, estado: 'APROBADO' } : {},
) {
  const posts: string[] = []

  mocks.apiRequest.mockImplementation(async (path: string, _t: unknown, method?: string) => {
    if (method === 'POST') {
      posts.push(path)
      return post(path)
    }
    if (path.startsWith('/venta/mis-compras')) return state.orders
    if (path.includes('reembolso-estimado')) return { monto_reembolso: '45000.00', porcentaje_reembolso: 90 }
    if (path.startsWith('/venta/compras/')) return state.orders[0]
    return {}
  })

  return posts
}

async function submitPsePayment() {
  fireEvent.click(await screen.findByRole('button', { name: /completar pago/i }))
  expect(screen.getByRole('dialog').parentElement).toHaveClass('ev', 'mc-payment-scope')
  fireEvent.change(screen.getByLabelText('Banco'), { target: { value: 'BANCOLOMBIA' } })
  fireEvent.change(screen.getByLabelText('Número de documento'), { target: { value: '123456789' } })
  fireEvent.change(screen.getByLabelText('Correo electrónico'), { target: { value: 'ana@example.com' } })
  fireEvent.click(screen.getByRole('button', { name: /pagar ahora/i }))
}

beforeEach(() => {
  mocks.apiRequest.mockReset()
  mocks.downloadPurchaseReceipt.mockReset().mockResolvedValue(undefined)
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

describe('Descarga de tiquetes', () => {
  it('muestra la descarga en una compra pagada y solicita el PDF de esa compra', async () => {
    backend({ orders: [order({ id_compra: 412, estado: 'PAGADA' })] })
    render(<MisCompras token={token} selected={false} />)

    fireEvent.click(await screen.findByRole('button', { name: /Descargar tiquetes \(PDF\)/ }))

    await waitFor(() => {
      expect(mocks.downloadPurchaseReceipt).toHaveBeenCalledWith(412, token)
    })
  })
})

describe('Historial de compras · estados', () => {
  it('muestra los 4 estados de compra con su explicación', async () => {
    backend({
      orders: [
        order({ id_compra: 1, estado: 'PAGADA' }),
        order({ id_compra: 2, estado: 'EXPIRADA', tiquetes: [ticket({ estado: 'ANULADO' })] }),
        order({ id_compra: 3, estado: 'RECHAZADA', tiquetes: [ticket({ estado: 'ANULADO' })] }),
        order({ id_compra: 4, estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] }),
      ],
    })

    render(<MisCompras token={token} selected={false} />)

    expect(await screen.findByText('Compra confirmada. Tus tiquetes están activos.')).toBeInTheDocument()
    expect(screen.getByText('La reserva venció y las sillas fueron liberadas.')).toBeInTheDocument()
    expect(screen.getByText('La reserva se cerró y las sillas fueron liberadas.')).toBeInTheDocument()
    expect(screen.getByText('Paga antes de que venza la reserva para confirmar tus sillas.')).toBeInTheDocument()
  })

  it('RECHAZADA y EXPIRADA se ven como error y PAGADA como correcta', async () => {
    backend({
      orders: [
        order({ id_compra: 1, estado: 'PAGADA' }),
        order({ id_compra: 3, estado: 'RECHAZADA', tiquetes: [ticket({ estado: 'ANULADO' })] }),
      ],
    })

    const { container } = render(<MisCompras token={token} selected={false} />)
    await screen.findByText('Compra confirmada. Tus tiquetes están activos.')

    expect(container.querySelector('.mc-order--ok')).not.toBeNull()
    expect(container.querySelector('.mc-order--bad')).not.toBeNull()
  })

  it('solo una reserva pendiente permite pagar y abandonar; una pagada no', async () => {
    backend({
      orders: [
        order({
          id_compra: 4,
          estado: 'PENDIENTE',
          fecha_expiracion: '2099-01-10T08:00:00',
          tiquetes: [ticket({ estado: 'PENDIENTE' })],
        }),
        order({ id_compra: 5, estado: 'PAGADA' }),
      ],
    })

    render(<MisCompras token={token} selected={false} />)

    expect(await screen.findAllByRole('button', { name: /completar pago/i })).toHaveLength(1)
    expect(screen.getAllByRole('button', { name: /abandonar reserva/i })).toHaveLength(1)
  })

  it('solo se cancelan tiquetes activos de viajes futuros', async () => {
    backend({
      orders: [
        order({
          tiquetes: [
            ticket({ id_tiquete: 1 }),
            ticket({ id_tiquete: 2, estado: 'CANCELADO' }),
            ticket({ id_tiquete: 3, salida: '2000-01-01T08:00:00' }),
          ],
        }),
      ],
    })

    render(<MisCompras token={token} selected={false} />)

    expect(await screen.findAllByRole('button', { name: /cancelar tiquete/i })).toHaveLength(1)
  })
})

describe('Pagar y refrescar', () => {
  it('tras pagar vuelve a pedir el historial y aparece PAGADA sin recargar la página', async () => {
    const state = {
      orders: [
        order({ estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] }),
      ] as unknown[],
    }

    backend(state, () => {
      state.orders = [order({ estado: 'PAGADA' })]
      return { id_pago: 77, estado: 'APROBADO' }
    })

    render(<MisCompras token={token} selected={false} />)
    await submitPsePayment()

    expect(await screen.findByText('¡Pago confirmado!')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /descargar tiquetes \(pdf\)/i })).toHaveLength(2)
    fireEvent.click(screen.getByRole('button', { name: 'Finalizar' }))
    expect(await screen.findByText('Compra confirmada. Tus tiquetes están activos.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /completar pago/i })).toBeNull()
  })
})

describe('Errores de pago', () => {
  const pending = () =>
    order({ estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] })

  it('segundo pago (409) con la compra ya pagada: «Esta compra ya fue pagada.» y refresca', async () => {
    const state = { orders: [pending()] as unknown[] }

    backend(state, () => {
      state.orders = [order({ estado: 'PAGADA' })]
      throw new ApiError('Compra cerrada.', 409)
    })

    render(<MisCompras token={token} selected={false} />)
    await submitPsePayment()

    expect(await screen.findByText('Esta compra ya fue pagada.')).toBeInTheDocument()
    // el estado se refrescó
    expect(await screen.findByText('Compra confirmada. Tus tiquetes están activos.')).toBeInTheDocument()
  })

  it('reserva vencida (410): explica y ofrece volver a buscar el viaje', async () => {
    const state = { orders: [pending()] as unknown[] }
    backend(state, () => {
      throw new ApiError('La reserva venció.', 410)
    })

    window.location.hash = ''
    render(<MisCompras token={token} selected={false} />)
    await submitPsePayment()

    expect(await screen.findByText(/La reserva venció y las sillas fueron liberadas/)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /volver a buscar el viaje/i }))
    expect(window.location.hash).toBe('#inicio')
  })

  it('pago rechazado (402): muestra el mensaje del backend sin botón de buscar', async () => {
    const state = { orders: [pending()] as unknown[] }
    backend(state, () => {
      throw new ApiError('Pago rechazado. Puedes reintentar.', 402)
    })

    render(<MisCompras token={token} selected={false} />)
    await submitPsePayment()

    expect(await screen.findByText('Pago rechazado. Puedes reintentar.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /volver a buscar el viaje/i })).toBeNull()
  })
})

describe('Vencimiento de cancelación', () => {
  it('oculta Cancelar tiquete automáticamente cuando llega la hora de salida', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2099-01-10T12:59:50Z'))
    backend({
      orders: [order({
        tiquetes: [ticket({ salida: '2099-01-10T08:00:00' })],
      })],
    })

    render(<MisCompras token={token} selected={false} />)
    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
      await Promise.resolve()
    })

    expect(screen.getByRole('button', { name: /cancelar tiquete/i })).toBeInTheDocument()

    await act(async () => {
      vi.setSystemTime(new Date('2099-01-10T13:00:01Z'))
      vi.advanceTimersByTime(1000)
    })

    expect(screen.queryByRole('button', { name: /cancelar tiquete/i })).not.toBeInTheDocument()
  })
})

describe('Paginación del historial', () => {
  it('muestra cinco compras por página, conserva las páginas numeradas y no ofrece selector de cantidad', async () => {
    backend({
      orders: Array.from({ length: 12 }, (_, index) =>
        order({
          id_compra: index + 1,
          tiquetes: [ticket({
            id_tiquete: index + 1,
            nombre_pasajero: `Pasajero ${index + 1}`,
            codigo: `TK-${index + 1}`,
          })],
        }),
      ),
    })

    render(<MisCompras token={token} selected={false} />)

    expect(await screen.findByText('Pasajero 1')).toBeInTheDocument()
    expect(screen.getByText('Pasajero 5')).toBeInTheDocument()
    expect(screen.queryByText('Pasajero 6')).not.toBeInTheDocument()
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Página 2' }))
    expect(await screen.findByText('Pasajero 6')).toBeInTheDocument()
    expect(screen.getByText('Pasajero 10')).toBeInTheDocument()
    expect(screen.queryByText('Pasajero 11')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Página 3' }))
    expect(await screen.findByText('Pasajero 11')).toBeInTheDocument()
    expect(screen.getByText('Pasajero 12')).toBeInTheDocument()
    expect(screen.queryByText('Pasajero 10')).not.toBeInTheDocument()
  })
})

describe('Métodos de pago del historial', () => {
  it('envía PSE y el banco elegido, nunca TARJETA', async () => {
    backend({ orders: [order({ estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] })] })

    render(<MisCompras token={token} selected={false} />)
    await submitPsePayment()

    expect(mocks.apiRequest).toHaveBeenCalledWith(
      '/venta/compras/1/pagos',
      token,
      'POST',
      { metodo: 'PSE', entidad: 'BANCOLOMBIA' },
    )
    expect(await screen.findByText('¡Pago confirmado!')).toBeInTheDocument()
  })

  it('permite pagar con Nequi y valida el número celular', async () => {
    backend({ orders: [order({ estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] })] })

    render(<MisCompras token={token} selected={false} />)
    fireEvent.click(await screen.findByRole('button', { name: /completar pago/i }))
    fireEvent.click(screen.getByRole('radio', { name: /nequi/i }))
    fireEvent.change(screen.getByLabelText(/número de celular asociado a nequi/i), {
      target: { value: '3001234567' },
    })
    fireEvent.click(screen.getByRole('button', { name: /pagar ahora/i }))

    await waitFor(() => expect(mocks.apiRequest).toHaveBeenCalledWith(
      '/venta/compras/1/pagos',
      token,
      'POST',
      { metodo: 'NEQUI' },
    ))
    expect(await screen.findByText('¡Pago confirmado!')).toBeInTheDocument()
  })
})

describe('Abandonar', () => {
  it('si la compra ya estaba pagada, avisa y no la presenta como abandonada', async () => {
    const state = { orders: [order({ estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] })] as unknown[] }
    vi.spyOn(window, 'confirm').mockReturnValue(true)

    backend(state, () => {
      state.orders = [order({ estado: 'PAGADA' })]
      return { estado: 'PAGADA' } // el backend responde sin error
    })

    render(<MisCompras token={token} selected={false} />)
    fireEvent.click(await screen.findByRole('button', { name: /abandonar reserva/i }))

    expect(await screen.findByText(/ya fue pagada, por eso no se puede abandonar/)).toBeInTheDocument()
  })

  it('una reserva pendiente se abandona sin avisos de error', async () => {
    const state = { orders: [order({ estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] })] as unknown[] }
    vi.spyOn(window, 'confirm').mockReturnValue(true)

    const posts = backend(state, () => {
      state.orders = [order({ estado: 'RECHAZADA', tiquetes: [ticket({ estado: 'ANULADO' })] })]
      return { estado: 'RECHAZADA' }
    })

    render(<MisCompras token={token} selected={false} />)
    fireEvent.click(await screen.findByRole('button', { name: /abandonar reserva/i }))

    await waitFor(() => expect(posts).toEqual(['/venta/compras/1/abandonar']))
    expect(await screen.findByText('La reserva se cerró y las sillas fueron liberadas.')).toBeInTheDocument()
    expect(screen.queryByText(/no se puede abandonar/)).toBeNull()
  })
})

describe('Cancelar tiquete', () => {
  it('muestra el porcentaje y monto del backend y, al confirmar, el reembolso devuelto', async () => {
    const state = { orders: [order()] as unknown[] }

    const posts = backend(state, () => ({ monto_reembolso: '27000.00', porcentaje_reembolso: 90 }))

    render(<MisCompras token={token} selected={false} />)
    fireEvent.click(await screen.findByRole('button', { name: /cancelar tiquete/i }))

    // estimación que entrega el backend
    expect(await screen.findByText(/Reembolso del 90%/)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /confirmar cancelación/i }))

    await waitFor(() => expect(posts).toEqual(['/venta/tiquetes/9/cancelar']))
    const notice = await screen.findByText(/Tiquete cancelado\. Reembolso aprobado del 90%/)
    expect(within(notice.parentElement as HTMLElement).getByText(/27\.000/)).toBeInTheDocument()
  })
})

describe('Errores de cancelación y red', () => {
  it('estimación sin reembolso (0%): lo explica antes de confirmar', async () => {
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/mis-compras')) return [order()]
      if (path.includes('reembolso-estimado')) return { monto_reembolso: '0.00', porcentaje_reembolso: 0 }
      return {}
    })

    render(<MisCompras token={token} selected={false} />)
    fireEvent.click(await screen.findByRole('button', { name: /cancelar tiquete/i }))

    expect(await screen.findByText(/Reembolso del 0%/)).toBeInTheDocument()
    expect(screen.getByText('Si cancelas ahora no recibirás reembolso.')).toBeInTheDocument()
  })

  it('la pasarela rechaza el reembolso (402): el tiquete sigue activo y se explica', async () => {
    const posts = backend({ orders: [order()] }, () => {
      throw new ApiError('La pasarela rechazó el reembolso.', 402)
    })

    render(<MisCompras token={token} selected={false} />)
    fireEvent.click(await screen.findByRole('button', { name: /cancelar tiquete/i }))
    fireEvent.click(await screen.findByRole('button', { name: /confirmar cancelación/i }))

    await waitFor(() => expect(posts).toEqual(['/venta/tiquetes/9/cancelar']))
    expect(await screen.findByText(/el tiquete no se canceló/)).toBeInTheDocument()
  })

  it('el viaje ya salió (409): muestra el mensaje del backend y refresca', async () => {
    backend({ orders: [order()] }, () => {
      throw new ApiError('El viaje ya salió.', 409)
    })

    render(<MisCompras token={token} selected={false} />)
    fireEvent.click(await screen.findByRole('button', { name: /cancelar tiquete/i }))
    fireEvent.click(await screen.findByRole('button', { name: /confirmar cancelación/i }))

    expect(await screen.findByText('El viaje ya salió.')).toBeInTheDocument()
  })

  it('sin conexión: mensaje claro en vez de «Failed to fetch»', async () => {
    backend({ orders: [order({ estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] })] }, () => {
      throw new TypeError('Failed to fetch')
    })

    render(<MisCompras token={token} selected={false} />)
    await submitPsePayment()

    expect(await screen.findByText(/No se pudo conectar con el servidor/)).toBeInTheDocument()
  })
})
