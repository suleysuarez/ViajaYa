// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { PurchaseFlow } from './PurchaseFlow'
import type { Seat, Trip } from '../types/travel'

const mocks = vi.hoisted(() => ({
  search: vi.fn(),
  seats: vi.fn(),
  cities: vi.fn(),
  apiRequest: vi.fn(),
  downloadPurchaseReceipt: vi.fn(),
}))

vi.mock('../services/api', () => ({
  travelApi: { search: mocks.search, seats: mocks.seats, cities: mocks.cities },
  apiRequest: mocks.apiRequest,
  downloadPurchaseReceipt: mocks.downloadPurchaseReceipt,
}))

const token = async () => 'jwt'
const HOUR = 3600000
const base = Date.now() + 86400000

const trip = (over: Partial<Trip> = {}): Trip => ({
  id: '10',
  origin: 'Cúcuta',
  destination: 'Pamplona',
  departure: base,
  arrival: base + 2 * HOUR,
  price: 30000,
  bus: 'ABC123',
  driver: '',
  capacity: 8,
  available: 6,
  ...over,
})

const seat = (id: number, over: Partial<Seat> = {}): Seat => ({
  id,
  number: id,
  category: 'ESTANDAR',
  premium: false,
  surcharge: 0,
  state: 'Libre',
  ...over,
})

const seatList = () => [
  seat(1),
  seat(2),
  seat(3, { category: 'PREFERENCIAL', premium: true, surcharge: 6000 }),
  seat(4, { state: 'Ocupada' }),
  seat(5),
  seat(6),
  seat(7),
  seat(8),
]

const trips = () => [
  trip(),
  trip({ id: '11', departure: base + 3 * HOUR, arrival: base + 5 * HOUR, price: 38000, bus: 'XYZ987' }),
]

function setup(props: Partial<Parameters<typeof PurchaseFlow>[0]> = {}) {
  return render(<PurchaseFlow token={token} {...props} />)
}

const seatButton = (n: number) =>
  screen.getByRole('button', { name: new RegExp('^Silla ' + n + ',') })

async function chooseFirstTrip() {
  const radios = await screen.findAllByRole('radio')
  fireEvent.click(radios[0])
  await screen.findByRole('button', { name: /^Silla 1,/ })
}

beforeEach(() => {
  // jsdom no implementa <dialog>: se simula abrir y cerrar con el atributo "open"
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }

  mocks.search.mockReset().mockResolvedValue(trips())
  mocks.seats.mockReset().mockResolvedValue(seatList())
  mocks.cities.mockReset().mockResolvedValue([])
  mocks.apiRequest.mockReset().mockResolvedValue({ id_compra: 101 })
  mocks.downloadPurchaseReceipt.mockReset().mockResolvedValue(undefined)
})

afterEach(cleanup)

describe('PurchaseFlow: salidas', () => {
  it('consulta las salidas de la ruta inicial y marca la más económica', async () => {
    setup()

    expect(await screen.findByText(/2 salidas el/)).toBeInTheDocument()
    expect(mocks.search).toHaveBeenCalledWith(
      expect.objectContaining({ origin: 'Cúcuta', destination: 'Pamplona' }),
    )
    expect(screen.getAllByRole('radio')).toHaveLength(2)
    expect(screen.getByText('Más económico')).toBeInTheDocument()
  })

  it('muestra un mensaje cuando no hay salidas', async () => {
    mocks.search.mockResolvedValue([])
    setup()

    expect(await screen.findByText(/No hay salidas para esa ruta y fecha/)).toBeInTheDocument()
    expect(screen.getByText('Elige una salida para ver las sillas.')).toBeInTheDocument()
  })

  it('muestra el error cuando falla la consulta', async () => {
    mocks.search.mockRejectedValue(new Error('No se pudo consultar la programación. Intenta más tarde.'))
    setup()

    expect(
      await screen.findByText('No se pudo consultar la programación. Intenta más tarde.'),
    ).toBeInTheDocument()
  })

  it('no busca si origen y destino son iguales', async () => {
    setup()
    await screen.findAllByRole('radio')
    mocks.search.mockClear()

    fireEvent.change(screen.getByLabelText(/Destino/), { target: { value: 'cucuta' } })
    fireEvent.click(screen.getByRole('button', { name: /Buscar/ }))

    expect(screen.getAllByText('El origen y el destino deben ser diferentes.').length).toBeGreaterThan(0)
    expect(mocks.search).not.toHaveBeenCalled()
  })

  it('usa la fecha y ruta originales del buscador del Home para listar todas las salidas', async () => {
    const search = {
      origin: 'Bogotá',
      destination: 'Medellín',
      date: '2026-12-18',
    }
    setup({
      initialTrip: trip({ id: '11', origin: search.origin, destination: search.destination }),
      initialSearch: search,
    })

    await screen.findByText(/2 salidas el/)
    expect(mocks.search).toHaveBeenCalledWith(search)
    expect(screen.getAllByRole('radio')).toHaveLength(2)
  })

  it('con un viaje inicial lo deja preseleccionado y pide sus sillas', async () => {
    setup({ initialTrip: trip({ id: '11' }) })

    await screen.findByRole('button', { name: /^Silla 1,/ })

    expect(mocks.seats).toHaveBeenCalledWith('11')
    expect(screen.getAllByRole('radio')[1]).toBeChecked()
  })
})

describe('PurchaseFlow: sillas', () => {
  it('al elegir una salida pide las sillas y las muestra con su estado', async () => {
    setup()
    await chooseFirstTrip()

    expect(mocks.seats).toHaveBeenCalledWith('10')
    expect(seatButton(1)).toBeEnabled()
    expect(seatButton(4)).toBeDisabled()
    expect(seatButton(3)).toHaveAccessibleName(/Preferencial/)
  })

  it('al elegir sillas actualiza el resumen y suma el recargo preferencial', async () => {
    setup()
    await chooseFirstTrip()

    fireEvent.click(seatButton(1))
    fireEvent.click(seatButton(3))

    expect(seatButton(1)).toHaveAttribute('aria-pressed', 'true')
    // 30.000 + (30.000 + 6.000 de recargo)
    expect(screen.getAllByText(/66\.000/).length).toBeGreaterThan(0)
    expect(screen.getByRole('button', { name: /Continuar/ })).toBeEnabled()
  })

  it('volver a tocar una silla la deselecciona', async () => {
    setup()
    await chooseFirstTrip()

    fireEvent.click(seatButton(1))
    fireEvent.click(seatButton(1))

    expect(seatButton(1)).toHaveAttribute('aria-pressed', 'false')
    expect(screen.getByRole('button', { name: /Elige una silla/ })).toBeDisabled()
  })

  it('no permite elegir más de 5 sillas', async () => {
    setup()
    await chooseFirstTrip()

    for (const n of [1, 2, 3, 5, 6, 7]) fireEvent.click(seatButton(n))

    const pressed = screen
      .getAllByRole('button', { name: /^Silla / })
      .filter((b) => b.getAttribute('aria-pressed') === 'true')
    expect(pressed).toHaveLength(5)
  })

  it('"Cancelar reserva" limpia la selección y vuelve a pedir la disponibilidad', async () => {
    setup()
    await chooseFirstTrip()
    fireEvent.click(seatButton(1))
    mocks.seats.mockClear()

    fireEvent.click(screen.getByRole('button', { name: 'Cancelar reserva' }))

    await waitFor(() => expect(mocks.seats).toHaveBeenCalledTimes(1))
    await waitFor(() => expect(seatButton(1)).toHaveAttribute('aria-pressed', 'false'))
  })

  it('avisa si otra persona tomó una silla elegida', async () => {
    setup()
    await chooseFirstTrip()
    fireEvent.click(seatButton(1))

    mocks.seats.mockResolvedValue(seatList().map((s) => (s.id === 1 ? { ...s, state: 'Ocupada' as const } : s)))
    await act(async () => {
      document.dispatchEvent(new Event('visibilitychange'))
    })

    expect(await screen.findByText(/La silla 1 ya no está disponible porque otra persona la tomó/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Elige una silla/ })).toBeDisabled()
  })
})

describe('PurchaseFlow: reserva', () => {
  it('sin sesión pide iniciar sesión en lugar de continuar', async () => {
    setup({ token: undefined })
    await chooseFirstTrip()

    const link = screen.getByRole('link', { name: /Iniciar sesión para reservar/ })
    expect(link).toHaveAttribute('href', '#ingresar')
    expect(screen.queryByRole('button', { name: /Continuar/ })).not.toBeInTheDocument()
  })

  async function toDialog(seats: number[] = [1]) {
    setup({ onPurchased: onPurchased })
    await chooseFirstTrip()
    seats.forEach((n) => fireEvent.click(seatButton(n)))
    fireEvent.click(screen.getByRole('button', { name: /Continuar/ }))
    return document.querySelector('dialog') as HTMLDialogElement
  }

  const onPurchased = vi.fn()
  beforeEach(() => onPurchased.mockReset())

  const fillPassenger = (id: number, name: string, document: string) => {
    fireEvent.change(document_input('nombre' + id), { target: { value: name } })
    fireEvent.change(document_input('documento' + id), { target: { value: document } })
  }
  const document_input = (name: string) =>
    window.document.querySelector(`input[name="${name}"]`) as HTMLInputElement

  it('pide nombre y documento de cada pasajero elegido', async () => {
    const dialog = await toDialog([1, 2])

    expect(dialog).toHaveAttribute('open')
    expect(within(dialog).getByText('Silla 1')).toBeInTheDocument()
    expect(within(dialog).getByText('Silla 2')).toBeInTheDocument()
    expect(within(dialog).getAllByLabelText('Nombre completo')).toHaveLength(2)
  })

  it('valida los datos antes de enviar', async () => {
    const dialog = await toDialog()

    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))
    expect(within(dialog).getByRole('alert')).toHaveTextContent('Silla 1: Escribe el nombre del pasajero.')

    fillPassenger(1, 'Ana Pérez', '12ab')
    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))
    expect(within(dialog).getByRole('alert')).toHaveTextContent('El documento debe tener solo números')

    expect(mocks.apiRequest).not.toHaveBeenCalled()
  })

  it('crea la compra con los datos del formulario y avisa que hay 10 minutos', async () => {
    const dialog = await toDialog([1, 3])
    fillPassenger(1, '  Ana Pérez  ', '123456')
    fillPassenger(3, 'Luis Gómez', '987654')

    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))

    expect(await screen.findByText(/Reserva creada\. Tienes 10 minutos/)).toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: 'Completa tu pago' })).toBeInTheDocument()
    expect(screen.getByLabelText('Banco')).toBeInTheDocument()
    expect(mocks.apiRequest).toHaveBeenCalledWith('/venta/compras', token, 'POST', {
      id_viaje: 10,
      pasajeros: [
        { id_silla: 1, nombre: 'Ana Pérez', documento: '123456' },
        { id_silla: 3, nombre: 'Luis Gómez', documento: '987654' },
      ],
    })
    expect(onPurchased).toHaveBeenCalledTimes(1)
  })

  it('abre el pago inmediatamente y cobra con Nequi usando solo el método', async () => {
    mocks.apiRequest
      .mockResolvedValueOnce({ id_compra: 101 })
      .mockResolvedValueOnce({ id_pago: 22, estado: 'APROBADO' })
    const dialog = await toDialog()
    fillPassenger(1, 'Ana Pérez', '123456')
    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))

    const paymentDialog = await screen.findByRole('dialog', { name: 'Completa tu pago' })
    fireEvent.click(within(paymentDialog).getByRole('radio', { name: /Nequi/ }))
    const phone = within(paymentDialog).getByLabelText(/Número de celular asociado a Nequi/)
    fireEvent.change(phone, { target: { value: '3001234567' } })
    fireEvent.click(within(paymentDialog).getByRole('button', { name: /Pagar ahora/ }))

    expect(await within(paymentDialog).findByText('¡Pago confirmado!')).toBeInTheDocument()
    fireEvent.click(within(paymentDialog).getByRole('button', { name: /Descargar tiquete \(PDF\)/ }))
    await waitFor(() => expect(mocks.downloadPurchaseReceipt).toHaveBeenCalledWith(101, token))
    expect(mocks.apiRequest).toHaveBeenLastCalledWith(
      '/venta/compras/101/pagos',
      token,
      'POST',
      { metodo: 'NEQUI' },
    )
  })

  it('permite escoger el banco en PSE y no solicita claves ni número de cuenta', async () => {
    const dialog = await toDialog()
    fillPassenger(1, 'Ana Pérez', '123456')
    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))

    const paymentDialog = await screen.findByRole('dialog', { name: 'Completa tu pago' })
    expect(within(paymentDialog).getByRole('option', { name: 'Bancolombia' })).toBeInTheDocument()
    expect(within(paymentDialog).getByLabelText('Tipo de persona')).toBeInTheDocument()
    expect(within(paymentDialog).getByLabelText('Tipo de documento')).toBeInTheDocument()
    expect(within(paymentDialog).getByLabelText('Número de documento')).toBeInTheDocument()
    expect(within(paymentDialog).getByLabelText('Correo electrónico')).toBeInTheDocument()
    expect(within(paymentDialog).queryByLabelText(/contraseña|clave|PIN|número de cuenta/i)).toBeNull()
  })

  it('envía el banco PSE seleccionado junto con el método de pago', async () => {
    mocks.apiRequest
      .mockResolvedValueOnce({ id_compra: 101 })
      .mockResolvedValueOnce({ id_pago: 22, estado: 'APROBADO' })
    const dialog = await toDialog()
    fillPassenger(1, 'Ana Pérez', '123456')
    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))

    const paymentDialog = await screen.findByRole('dialog', { name: 'Completa tu pago' })
    fireEvent.change(within(paymentDialog).getByLabelText('Banco'), {
      target: { value: 'BANCOLOMBIA' },
    })
    fireEvent.change(within(paymentDialog).getByLabelText('Número de documento'), {
      target: { value: '123456' },
    })
    fireEvent.change(within(paymentDialog).getByLabelText('Correo electrónico'), {
      target: { value: 'ana@example.com' },
    })
    fireEvent.click(within(paymentDialog).getByRole('button', { name: /Pagar ahora/ }))

    await within(paymentDialog).findByText('¡Pago confirmado!')
    expect(mocks.apiRequest).toHaveBeenLastCalledWith(
      '/venta/compras/101/pagos',
      token,
      'POST',
      { metodo: 'PSE', entidad: 'BANCOLOMBIA' },
    )
  })

  it('si la pasarela rechaza el pago mantiene el checkout para reintentar', async () => {
    mocks.apiRequest
      .mockResolvedValueOnce({ id_compra: 101 })
      .mockRejectedValueOnce(Object.assign(new Error('Pago rechazado. Puedes reintentar.'), { status: 402 }))
    const dialog = await toDialog()
    fillPassenger(1, 'Ana Pérez', '123456')
    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))
    const paymentDialog = await screen.findByRole('dialog', { name: 'Completa tu pago' })
    fireEvent.click(within(paymentDialog).getByRole('radio', { name: /Nequi/ }))
    fireEvent.change(
      within(paymentDialog).getByLabelText(/Número de celular asociado a Nequi/),
      { target: { value: '3001234567' } },
    )
    fireEvent.click(within(paymentDialog).getByRole('button', { name: /Pagar ahora/ }))

    expect(await within(paymentDialog).findByRole('alert')).toHaveTextContent('Pago rechazado. Puedes reintentar.')
    expect(within(paymentDialog).getByRole('button', { name: /Pagar ahora/ })).toBeEnabled()
  })

  it('muestra el error del servidor y deja reintentar', async () => {
    mocks.apiRequest.mockRejectedValue(new Error('La silla ya fue reservada.'))
    const dialog = await toDialog()
    fillPassenger(1, 'Ana Pérez', '123456')

    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))

    expect(await within(dialog).findByText('La silla ya fue reservada.')).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Reservar' })).toBeEnabled()
    expect(onPurchased).not.toHaveBeenCalled()
  })
})

/* Errores de la API en la búsqueda de salidas, las sillas y la reserva */
describe('PurchaseFlow: errores de la API', () => {
  const apiError = (message: string, status: number, code?: string) =>
    Object.assign(new Error(message), { status, code })

  async function reserveWith(error: Error) {
    mocks.apiRequest.mockRejectedValue(error)
    setup()
    await chooseFirstTrip()
    fireEvent.click(seatButton(1))
    fireEvent.click(screen.getByRole('button', { name: /Continuar/ }))

    const dialog = document.querySelector('dialog') as HTMLDialogElement
    fireEvent.change(dialog.querySelector('input[name="nombre1"]')!, { target: { value: 'Ana Pérez' } })
    fireEvent.change(dialog.querySelector('input[name="documento1"]')!, { target: { value: '123456' } })
    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))

    return dialog
  }

  it('silla tomada por otra persona (409): explica qué hacer y vuelve a pedir las sillas', async () => {
    const dialog = await reserveWith(apiError('La operación entra en conflicto con otro registro.', 409, 'SillaOcupada'))
    mocks.seats.mockClear()

    expect(await within(dialog).findByText(/ya fue tomada por otra persona/)).toBeInTheDocument()
    await waitFor(() => expect(mocks.seats).toHaveBeenCalled())
  })

  it('sesión vencida (401): pide iniciar sesión de nuevo', async () => {
    const dialog = await reserveWith(apiError('No autenticado', 401, 'NoAutenticado'))

    expect(await within(dialog).findByText(/Tu sesión venció/)).toBeInTheDocument()
  })

  it('más de 5 pasajeros (422): explica el límite', async () => {
    const dialog = await reserveWith(apiError('Revisa los datos enviados.', 422, 'LimitePasajeros'))

    expect(await within(dialog).findByText(/de 1 a 5 sillas/)).toBeInTheDocument()
  })

  it('un límite propio del servidor (409) conserva su explicación', async () => {
    const dialog = await reserveWith(
      apiError('Ya tienes 3 compras pendientes de pago.', 409, 'ConflictoDeDatos'),
    )

    expect(await within(dialog).findByText('Ya tienes 3 compras pendientes de pago.')).toBeInTheDocument()
  })

  it('servicio caído (500): mensaje claro y se puede reintentar', async () => {
    const dialog = await reserveWith(apiError('Internal Server Error', 500))

    expect(await within(dialog).findByText(/El servicio no está disponible/)).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Reservar' })).toBeEnabled()
  })

  it('sin conexión (estado 0): mensaje en español, no "Failed to fetch"', async () => {
    const dialog = await reserveWith(
      apiError('No se pudo conectar con el servidor. Revisa tu conexión e intenta de nuevo.', 0),
    )

    expect(await within(dialog).findByText(/No se pudo conectar con el servidor/)).toBeInTheDocument()
    expect(screen.queryByText(/Failed to fetch/)).not.toBeInTheDocument()
  })

  it('si fallan las sillas del viaje muestra el error y no deja elegir', async () => {
    mocks.seats.mockRejectedValue(apiError('No se pudieron cargar las sillas de este viaje.', 500))
    setup()
    fireEvent.click((await screen.findAllByRole('radio'))[0])

    expect((await screen.findAllByText(/El servicio no está disponible/)).length).toBeGreaterThan(0)
    expect(screen.queryByRole('button', { name: /^Silla 1,/ })).not.toBeInTheDocument()
  })

  it('si falla la búsqueda de salidas por la red lo dice en español', async () => {
    mocks.search.mockRejectedValue(
      apiError('No se pudo conectar con el servidor. Revisa tu conexión e intenta de nuevo.', 0),
    )
    setup()

    expect((await screen.findAllByText(/No se pudo conectar con el servidor/)).length).toBeGreaterThan(0)
  })
})