// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { PurchaseFlow } from './PurchaseFlow'
import { accessibilityViolations, describeViolations } from '../test-utils/axe'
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
const base = Date.now() + 86400000

const trip = (over: Partial<Trip> = {}): Trip => ({
  id: '10',
  origin: 'Cúcuta',
  destination: 'Pamplona',
  departure: base,
  arrival: base + 2 * 3600000,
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
  seat(5, { state: 'Reservada' }),
  seat(6),
  seat(7),
  seat(8),
]

const seatButton = (n: number) => screen.getByRole('button', { name: new RegExp('^Silla ' + n + ',') })

async function chooseTrip() {
  render(<PurchaseFlow token={token} />)
  fireEvent.click((await screen.findAllByRole('radio'))[0])
  await screen.findByRole('button', { name: /^Silla 1,/ })
}

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  Element.prototype.scrollIntoView = vi.fn()

  mocks.search.mockReset().mockResolvedValue([trip(), trip({ id: '11', price: 38000, bus: 'XYZ987' })])
  mocks.seats.mockReset().mockResolvedValue(seatList())
  mocks.cities.mockReset().mockResolvedValue([])
  mocks.apiRequest.mockReset().mockResolvedValue({ id_compra: 101 })
})

afterEach(cleanup)

describe('Selección de sillas · accesibilidad automática (axe)', () => {
  it('las salidas y el mapa de sillas no tienen violaciones', async () => {
    await chooseTrip()

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('con sillas elegidas y el diálogo de pasajeros abierto no tiene violaciones', async () => {
    await chooseTrip()
    fireEvent.click(seatButton(1))
    fireEvent.click(seatButton(3))
    fireEvent.click(screen.getByRole('button', { name: /Continuar/ }))

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('el checkout de pago PSE abierto no tiene violaciones', async () => {
    await chooseTrip()
    fireEvent.click(seatButton(1))
    fireEvent.click(screen.getByRole('button', { name: /Continuar al pago/ }))
    const passengerDialog = document.querySelector('dialog') as HTMLDialogElement
    fireEvent.change(passengerDialog.querySelector('input[name="nombre1"]')!, { target: { value: 'Ana Pérez' } })
    fireEvent.change(passengerDialog.querySelector('input[name="documento1"]')!, { target: { value: '123456' } })
    fireEvent.click(within(passengerDialog).getByRole('button', { name: 'Reservar' }))

    const paymentDialog = await screen.findByRole('dialog', { name: 'Completa tu pago' })
    expect(within(paymentDialog).getByLabelText('Banco')).toBeInTheDocument()
    const violations = await accessibilityViolations()
    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('con errores de validación y del servidor no tiene violaciones', async () => {
    mocks.apiRequest.mockRejectedValue(Object.assign(new Error('x'), { status: 500 }))
    await chooseTrip()
    fireEvent.click(seatButton(1))
    fireEvent.click(screen.getByRole('button', { name: /Continuar/ }))
    const dialog = document.querySelector('dialog') as HTMLDialogElement

    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))
    await within(dialog).findByRole('alert')
    expect(await accessibilityViolations(), 'validación').toEqual([])

    fireEvent.change(dialog.querySelector('input[name="nombre1"]')!, { target: { value: 'Ana Pérez' } })
    fireEvent.change(dialog.querySelector('input[name="documento1"]')!, { target: { value: '123456' } })
    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))
    await within(dialog).findByText(/El servicio no está disponible/)
    expect(await accessibilityViolations(), 'servidor').toEqual([])
  })

  it('sin salidas y con error de consulta no tiene violaciones', async () => {
    mocks.search.mockResolvedValue([])
    render(<PurchaseFlow token={token} />)
    await screen.findByText(/No hay salidas para esa ruta y fecha/)
    expect(await accessibilityViolations(), 'sin salidas').toEqual([])
    cleanup()

    mocks.search.mockRejectedValue(new Error('No se pudo consultar la programación. Intenta más tarde.'))
    render(<PurchaseFlow token={token} />)
    await screen.findAllByText(/No se pudo consultar la programación/)
    expect(await accessibilityViolations(), 'con error').toEqual([])
  })
})

describe('Selección de sillas · teclado, etiquetas y mensajes', () => {
  it('cada silla es un botón con su número, categoría y estado en el nombre', async () => {
    await chooseTrip()

    expect(seatButton(1)).toHaveAccessibleName(/Silla 1, Normal, libre/)
    expect(seatButton(3)).toHaveAccessibleName(/Silla 3, Preferencial, libre/)
    expect(seatButton(4)).toHaveAccessibleName(/Silla 4, .*ocupada/)
    expect(seatButton(5)).toHaveAccessibleName(/Silla 5, .*reservada/)
  })

  it('las sillas ocupadas y reservadas no se pueden elegir con el teclado', async () => {
    await chooseTrip()

    expect(seatButton(4)).toBeDisabled()
    expect(seatButton(5)).toBeDisabled()
    expect(seatButton(1)).toBeEnabled()
  })

  it('el estado elegido se comunica con aria-pressed, no solo con el color', async () => {
    await chooseTrip()

    expect(seatButton(1)).toHaveAttribute('aria-pressed', 'false')
    fireEvent.click(seatButton(1))
    expect(seatButton(1)).toHaveAttribute('aria-pressed', 'true')
  })

  it('las sillas elegidas se anuncian en una región en vivo', async () => {
    await chooseTrip()
    fireEvent.click(seatButton(1))

    const live = document.querySelector('.ev-picked[aria-live="polite"]')

    expect(live).not.toBeNull()
    expect(live).toHaveTextContent(/1/)
  })

  it('las salidas se eligen con botones de opción (flechas y espacio)', async () => {
    render(<PurchaseFlow token={token} />)

    const radios = await screen.findAllByRole('radio')

    expect(radios).toHaveLength(2)
    for (const radio of radios) expect(radio).toHaveAccessibleName()
  })

  it('cada campo del diálogo tiene su etiqueta y dice a qué silla pertenece', async () => {
    await chooseTrip()
    fireEvent.click(seatButton(1))
    fireEvent.click(seatButton(3))
    fireEvent.click(screen.getByRole('button', { name: /Continuar/ }))
    const dialog = document.querySelector('dialog') as HTMLDialogElement

    for (const input of dialog.querySelectorAll('input')) {
      expect(input).toHaveAccessibleName()
    }
    expect(within(dialog).getAllByLabelText('Nombre completo')).toHaveLength(2)
    expect(within(dialog).getAllByLabelText(/Documento/)).toHaveLength(2)
    expect(within(dialog).getByText(/^Silla 1/)).toBeInTheDocument()
    expect(within(dialog).getByText(/^Silla 3/)).toBeInTheDocument()
  })

  it('el diálogo está nombrado y los errores se anuncian como alerta', async () => {
    await chooseTrip()
    fireEvent.click(seatButton(1))
    fireEvent.click(screen.getByRole('button', { name: /Continuar/ }))
    const dialog = document.querySelector('dialog') as HTMLDialogElement

    expect(dialog).toHaveAccessibleName()

    fireEvent.click(within(dialog).getByRole('button', { name: 'Reservar' }))

    expect(await within(dialog).findByRole('alert')).toHaveTextContent(/Silla 1: /)
  })

  it('las imágenes decorativas no se anuncian', async () => {
    await chooseTrip()

    for (const image of document.querySelectorAll('img')) {
      expect(image.getAttribute('alt')).not.toBeNull()
    }
  })
})