// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Perfil } from './Perfil'

const mocks = vi.hoisted(() => ({ apiRequest: vi.fn() }))

vi.mock('../services/api', () => {
  class ApiError extends Error {
    status: number
    fieldErrors: Record<string, string>
    constructor(message: string, status: number, fieldErrors: Record<string, string> = {}) {
      super(message)
      this.status = status
      this.fieldErrors = fieldErrors
    }
  }

  return { apiRequest: mocks.apiRequest, ApiError }
})

import { ApiError } from '../services/api'

const token = async () => 'jwt'

const user = (over = {}) => ({
  nombre: 'Ana',
  apellido: 'Pérez',
  correo: 'ana@correo.com',
  telefono: null,
  tipo_documento: null,
  num_documento: null,
  puntos_acumulados: 42,
  ...over,
})

const ticket = (over = {}) => ({
  id_tiquete: 9,
  codigo: 'TK9',
  origen: 'Cúcuta',
  destino: 'Pamplona',
  salida: '2099-01-10T08:00:00',
  nombre_pasajero: 'Ana Pérez',
  numero_silla: 12,
  estado: 'ACTIVO',
  clase_pasaje: 'PREFERENCIAL',
  recargo_aplicado: '5000.00',
  ...over,
})

const order = (over = {}) => ({
  id_compra: 1,
  estado: 'PAGADA',
  total: 35000,
  puntos_ganados: 3,
  fecha_expiracion: '2099-01-10T08:00:00',
  tiquetes: [ticket()],
  ...over,
})

function backend(me = user(), orders: unknown[] = [order()], patch?: () => unknown) {
  const calls: { path: string; method?: string; body?: unknown }[] = []

  mocks.apiRequest.mockImplementation(async (path: string, _t: unknown, method?: string, body?: unknown) => {
    calls.push({ path, method, body })
    if (method === 'PATCH') return patch ? patch() : { ...me, ...(body as object) }
    if (path === '/acceso/me') return me
    if (path.startsWith('/venta/mis-compras')) return orders
    return {}
  })

  return calls
}

beforeEach(() => {
  mocks.apiRequest.mockReset()
})

afterEach(() => cleanup())

describe('Perfil · datos', () => {
  it('muestra puntos y próximos viajes, sin duplicar el historial de compras', async () => {
    backend()
    render(<Perfil token={token} />)

    expect(await screen.findByText('42')).toBeInTheDocument()
    expect(screen.getByText(/Silla 12 · Preferencial · recargo/)).toBeInTheDocument()
    expect(screen.getByText('+3 puntos')).toBeInTheDocument()
    expect(screen.getByText('PAGADA')).toBeInTheDocument()
    expect(screen.queryByText('Historial reciente')).not.toBeInTheDocument()
    expect(screen.getByText('¿Por qué tengo estos puntos?')).toBeInTheDocument()
  })

  it('nunca muestra puntos negativos', async () => {
    backend(user({ puntos_acumulados: -8 }))
    render(<Perfil token={token} />)

    expect(await screen.findByText('0')).toBeInTheDocument()
  })

  it('estados vacíos con mensajes claros', async () => {
    backend(user(), [])
    render(<Perfil token={token} />)

    expect(await screen.findByText(/No tienes viajes próximos/)).toBeInTheDocument()
    expect(screen.getByText('No tienes reservas pendientes de pago.')).toBeInTheDocument()
    expect(screen.queryByText('Historial reciente')).not.toBeInTheDocument()
  })

  it('limita la lista de próximos viajes a cinco', async () => {
    const orders = Array.from({ length: 7 }, (_, i) => order({ id_compra: i + 1, tiquetes: [ticket({ id_tiquete: i + 1, codigo: `TK${i + 1}`, numero_silla: i + 1 })] }))
    backend(user(), orders)
    render(<Perfil token={token} />)
    expect(await screen.findByText('Tiquete TK1')).toBeInTheDocument()
    expect(screen.getByText('Tiquete TK5')).toBeInTheDocument()
    expect(screen.queryByText('Tiquete TK6')).not.toBeInTheDocument()
  })

  it('lista las reservas pendientes de pago', async () => {
    backend(user(), [order({ id_compra: 5, estado: 'PENDIENTE', tiquetes: [ticket({ estado: 'PENDIENTE' })] })])
    render(<Perfil token={token} />)

   expect(await screen.findByText('Compra 5')).toBeInTheDocument()
    expect(screen.getByText(/Vence en/)).toBeInTheDocument()
  })

  it('un error de red muestra el mensaje y permite reintentar', async () => {
    mocks.apiRequest.mockRejectedValueOnce(new TypeError('Failed to fetch'))
    backend()
    mocks.apiRequest.mockRejectedValueOnce(new TypeError('Failed to fetch'))

    render(<Perfil token={token} />)

    expect(await screen.findByText(/Revisa tu conexión/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /reintentar/i })).toBeInTheDocument()
  })
})

describe('Perfil · validación del formulario (B2)', () => {
  async function abrir() {
    const calls = backend()
    render(<Perfil token={token} />)
    await screen.findByText('42')
    return calls
  }

  it('muestra un error por campo y no envía nada si hay errores', async () => {
    const calls = await abrir()

    fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: 'abc' } })
    fireEvent.change(screen.getByLabelText('Tipo de documento'), { target: { value: 'CC' } })
    fireEvent.change(screen.getByLabelText('Número de documento'), { target: { value: '12' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))

    expect(await screen.findByText(/Escribe un teléfono válido/)).toBeInTheDocument()
    expect(screen.getByText(/entre 6 y 10 caracteres/)).toBeInTheDocument()
    expect(calls.some((c) => c.method === 'PATCH')).toBe(false)
  })

  it('exige el tipo si se escribe un número de documento', async () => {
    await abrir()

    fireEvent.change(screen.getByLabelText('Número de documento'), { target: { value: '1098765432' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))

    expect(await screen.findByText('Selecciona el tipo de documento.')).toBeInTheDocument()
  })

  it('guarda los datos válidos limpios y confirma', async () => {
    const calls = await abrir()

    fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '300 123 4567' } })
    fireEvent.change(screen.getByLabelText('Tipo de documento'), { target: { value: 'CC' } })
    fireEvent.change(screen.getByLabelText('Número de documento'), { target: { value: '1098765432' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))

    expect(await screen.findByText('Tus datos se guardaron.')).toBeInTheDocument()
    const patch = calls.find((c) => c.method === 'PATCH')
    expect(patch?.body).toEqual({
      telefono: '3001234567',
      tipo_documento: 'CC',
      num_documento: '1098765432',
    })
  })

  it('un documento repetido (409) se muestra en su campo', async () => {
    backend(user(), [order()], () => {
      throw new ApiError('Conflicto de datos', 409)
    })
    render(<Perfil token={token} />)
    await screen.findByText('42')

    fireEvent.change(screen.getByLabelText('Tipo de documento'), { target: { value: 'CC' } })
    fireEvent.change(screen.getByLabelText('Número de documento'), { target: { value: '1098765432' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))

    expect(await screen.findByText('Ese documento ya está registrado en otra cuenta.')).toBeInTheDocument()
  })

  it('los errores por campo que envía el backend (422) se ponen en cada campo', async () => {
    backend(user(), [order()], () => {
      throw new ApiError('Revisa los datos del formulario.', 422, { telefono: 'Teléfono inválido en el servidor' })
    })
    render(<Perfil token={token} />)
    await screen.findByText('42')

    fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '3001234567' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))

    expect(await screen.findByText('Teléfono inválido en el servidor')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByLabelText('Teléfono')).toHaveAttribute('aria-invalid', 'true'))
  })

  it('un fallo de red al guardar muestra un mensaje general', async () => {
    backend(user(), [order()], () => {
      throw new TypeError('Failed to fetch')
    })
    render(<Perfil token={token} />)
    await screen.findByText('42')

    fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '3001234567' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))

    expect(await screen.findByText(/No se pudo guardar/)).toBeInTheDocument()
  })
})

describe('Perfil · errores de la API al guardar', () => {
  async function saveWith(error: Error) {
    backend(user(), [order()], () => {
      throw error
    })
    render(<Perfil token={token} />)
    await screen.findByText('42')

    fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '3001234567' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))
  }

  it('sesión vencida (401): pide iniciar sesión de nuevo', async () => {
    await saveWith(new ApiError('No autenticado', 401))

    expect(await screen.findByText(/Tu sesión venció/)).toBeInTheDocument()
  })

  it('servicio caído (500): mensaje claro y el formulario sigue usable', async () => {
    await saveWith(new ApiError('Internal Server Error', 500))

    expect(await screen.findByText(/El servicio no está disponible/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /guardar cambios/i })).toBeEnabled()
  })

  it('sin conexión con el servidor (estado 0): mensaje en español', async () => {
    await saveWith(new ApiError('No se pudo conectar con el servidor. Revisa tu conexión e intenta de nuevo.', 0))

    expect(await screen.findByText(/No se pudo conectar con el servidor/)).toBeInTheDocument()
  })

  it('los campos respetan el límite de 15 caracteres del backend', async () => {
    backend()
    render(<Perfil token={token} />)
    await screen.findByText('42')

    expect(screen.getByLabelText('Número de documento')).toHaveAttribute('maxlength', '15')
    expect(screen.getByLabelText('Teléfono')).toHaveAttribute('maxlength', '20')
  })

  it('un campo sin error no apunta a un mensaje que no existe', async () => {
    backend()
    render(<Perfil token={token} />)
    await screen.findByText('42')

    expect(screen.getByLabelText('Teléfono')).not.toHaveAttribute('aria-describedby')
    expect(screen.getByLabelText('Número de documento')).not.toHaveAttribute('aria-describedby')
  })

  it('con error, el campo queda enlazado a su mensaje', async () => {
    backend()
    render(<Perfil token={token} />)
    await screen.findByText('42')

    fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '12' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))

    const field = await screen.findByLabelText('Teléfono')
    const id = field.getAttribute('aria-describedby')

    expect(id).toBe('pf-telefono-error')
    expect(document.getElementById(id!)).toHaveTextContent(/teléfono válido/)
  })
})