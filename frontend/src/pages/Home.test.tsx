// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Home } from './Home'
import { day } from '../utils/format'
import type { Trip } from '../types/travel'

const mocks = vi.hoisted(() => ({ search: vi.fn(), cities: vi.fn() }))

vi.mock('../services/api', () => ({
  travelApi: { search: mocks.search, cities: mocks.cities },
}))

const HOUR = 3600000
const departure = Date.now() + 2 * 86400000

const trip = (over: Partial<Trip> = {}): Trip => ({
  id: '1',
  origin: 'Bogotá',
  destination: 'Medellín',
  departure,
  arrival: departure + 9 * HOUR,
  price: 85000,
  bus: 'ABC123',
  driver: '',
  capacity: 40,
  available: 12,
  ...over,
})

type Overrides = Partial<{
  demo: boolean
  trips: Trip[]
  choose: (t: Trip) => void
}>

function setup(over: Overrides = {}) {
  const choose = over.choose ?? vi.fn()
  render(
    <Home
      demo={over.demo ?? false}
      trips={over.trips ?? []}
      orders={[]}
      choose={choose}
    />,
  )
  return { choose }
}

function fill(origin: string, destination: string, date = day(departure)) {
  fireEvent.change(screen.getByLabelText(/Origen/), { target: { value: origin } })
  fireEvent.change(screen.getByLabelText(/Destino/), { target: { value: destination } })
  fireEvent.change(screen.getByLabelText(/Fecha de salida/), { target: { value: date } })
}

const submit = () => fireEvent.click(screen.getByRole('button', { name: /Buscar viajes/ }))

beforeEach(() => {
  mocks.search.mockReset()
  mocks.cities.mockReset()
  mocks.cities.mockResolvedValue([])
  Element.prototype.scrollIntoView = vi.fn()
})

afterEach(cleanup)

describe('Home: presentación', () => {
  it('muestra el título, el buscador y los destinos destacados', () => {
    setup()

    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Tu próximo viaje')
    expect(screen.getByRole('heading', { name: /Busca tu viaje/ })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Destinos destacados' })).toBeInTheDocument()
    expect(screen.getByLabelText(/Origen/)).toBeRequired()
    expect(screen.getByLabelText(/Destino/)).toBeRequired()
  })

  it('la imagen del bus tiene texto alternativo', () => {
    setup()
    expect(screen.getByAltText('Bus intermunicipal ViajaYa')).toBeInTheDocument()
  })

  it('el botón de ver conexiones alterna entre destacados y todas', () => {
    setup()
    const toggle = screen.getByRole('button', { name: /Ver las 20 conexiones/ })
    const before = screen.getAllByText(/^Desde /).length

    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(toggle)

    const open = screen.getByRole('button', { name: /Ver destacados/ })
    expect(open).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getAllByText(/^Desde /).length).toBeGreaterThan(before)
  })

  it('elegir un destino destacado llena el formulario', () => {
    setup()
    const card = screen.getAllByText(/^Desde /)[0].closest('button') as HTMLButtonElement
    const origin = card.querySelector('small')!.textContent!.replace('Desde ', '')
    const destination = card.querySelector('strong')!.textContent!

    fireEvent.click(card)

    expect(screen.getByLabelText(/Origen/)).toHaveValue(origin)
    expect(screen.getByLabelText(/Destino/)).toHaveValue(destination)
  })
})

describe('Home: buscador', () => {
  it('intercambia origen y destino', () => {
    setup()
    fill('Bogotá', 'Medellín')

    fireEvent.click(screen.getByRole('button', { name: 'Intercambiar origen y destino' }))

    expect(screen.getByLabelText(/Origen/)).toHaveValue('Medellín')
    expect(screen.getByLabelText(/Destino/)).toHaveValue('Bogotá')
  })

  it('no busca si origen y destino son la misma ciudad', () => {
    setup()
    fill('Bogotá', ' bogotá ')

    submit()

    expect(screen.getByText('Elige dos ciudades diferentes.')).toBeInTheDocument()
    expect(mocks.search).not.toHaveBeenCalled()
  })

  it('al cambiar un campo se limpian los resultados anteriores', async () => {
    mocks.search.mockResolvedValue([trip()])
    setup()
    fill('Bogotá', 'Medellín')
    submit()
    await screen.findByText('1 viaje encontrado')

    fireEvent.change(screen.getByLabelText(/Destino/), { target: { value: 'Cali' } })

    expect(screen.queryByText('1 viaje encontrado')).not.toBeInTheDocument()
  })
})

describe('Home: búsqueda con la API', () => {
  it('consulta la API con los datos del formulario y muestra los viajes', async () => {
    mocks.search.mockResolvedValue([trip(), trip({ id: '2', price: 90000 })])
    setup()
    fill('Bogotá', 'Medellín')

    submit()

    expect(await screen.findByText('2 viajes encontrados')).toBeInTheDocument()
    expect(mocks.search).toHaveBeenCalledWith({
      origin: 'Bogotá',
      destination: 'Medellín',
      date: day(departure),
    })
    expect(screen.getAllByText('12 sillas disponibles')).toHaveLength(2)
    expect(screen.getAllByRole('button', { name: /Seleccionar/ })).toHaveLength(2)
  })

  it('usa el singular cuando hay un solo viaje', async () => {
    mocks.search.mockResolvedValue([trip()])
    setup()
    fill('Bogotá', 'Medellín')

    submit()

    expect(await screen.findByText('1 viaje encontrado')).toBeInTheDocument()
  })

  it('muestra un mensaje cuando no hay viajes', async () => {
    mocks.search.mockResolvedValue([])
    setup()
    fill('Bogotá', 'Medellín')

    submit()

    expect(await screen.findByText('Sin viajes disponibles')).toBeInTheDocument()
    expect(screen.getByText('0 viajes encontrados')).toBeInTheDocument()
  })

  it('muestra el error de la API', async () => {
    mocks.search.mockRejectedValue(new Error('No se pudo consultar la programación. Intenta más tarde.'))
    setup()
    fill('Bogotá', 'Medellín')

    submit()

    expect(
      await screen.findByText('No se pudo consultar la programación. Intenta más tarde.'),
    ).toBeInTheDocument()
    expect(screen.queryByText('Resultados de búsqueda')).not.toBeInTheDocument()
  })

  it('deshabilita el botón mientras busca', async () => {
    let resolve: (v: Trip[]) => void = () => {}
    mocks.search.mockReturnValue(new Promise<Trip[]>((r) => (resolve = r)))
    setup()
    fill('Bogotá', 'Medellín')

    submit()

    expect(screen.getByRole('button', { name: 'Buscando…' })).toBeDisabled()
    resolve([])
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Buscar viajes/ })).toBeEnabled(),
    )
  })

  it('un viaje sin sillas no se puede seleccionar', async () => {
    mocks.search.mockResolvedValue([trip({ available: 0 })])
    setup()
    fill('Bogotá', 'Medellín')

    submit()

    expect(await screen.findByRole('button', { name: /Sin disponibilidad/ })).toBeDisabled()
  })

  it('seleccionar un viaje llama a choose con ese viaje', async () => {
    const t = trip()
    mocks.search.mockResolvedValue([t])
    const { choose } = setup()
    fill('Bogotá', 'Medellín')
    submit()

    fireEvent.click(await screen.findByRole('button', { name: /Seleccionar/ }))

    expect(choose).toHaveBeenCalledWith(t)
  })

  it('carga las ciudades sugeridas desde la API', async () => {
    mocks.cities.mockResolvedValue(['Bogotá', 'Cali'])
    const { container } = render(
      <Home demo={false} trips={[]} orders={[]} choose={() => {}} />,
    )

    await waitFor(() =>
      expect(container.querySelectorAll('#ciudades option')).toHaveLength(2),
    )
  })
})

describe('Home: modo demostración', () => {
  it('filtra los viajes de ejemplo sin tocar la API y sin importar tildes', async () => {
    setup({ demo: true, trips: [trip()] })
    fill('bogota', 'MEDELLIN')

    submit()

    expect(await screen.findByText('1 viaje encontrado')).toBeInTheDocument()
    expect(mocks.search).not.toHaveBeenCalled()
    expect(mocks.cities).not.toHaveBeenCalled()
  })

  it('no muestra viajes cancelados, pasados ni de otra fecha', async () => {
    setup({
      demo: true,
      trips: [
        trip({ id: 'a', cancelled: true }),
        trip({ id: 'b', departure: Date.now() - HOUR, arrival: Date.now() }),
        trip({ id: 'c', departure: departure + 3 * 86400000, arrival: departure + 3 * 86400000 + HOUR }),
      ],
    })
    fill('Bogotá', 'Medellín')

    submit()

    expect(await screen.findByText('Sin viajes disponibles')).toBeInTheDocument()
  })
})
