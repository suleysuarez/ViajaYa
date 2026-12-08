// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Home } from './Home'
import { day } from '../utils/format'
import type { Search, Trip } from '../types/travel'

const mocks = vi.hoisted(() => ({ search: vi.fn(), cities: vi.fn(), routes: vi.fn() }))

vi.mock('../services/api', () => ({
  travelApi: { search: mocks.search, cities: mocks.cities, routes: mocks.routes },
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
  choose: (t: Trip, search: Search) => void
}>

function setup(over: Overrides = {}) {
  const choose = over.choose ?? vi.fn()
  render(
    <Home
      choose={choose}
    />,
  )
  return { choose }
}

function fill(origin: string, destination: string, date = day(departure)) {
  fireEvent.change(screen.getByLabelText(/Origen/), { target: { value: origin } })
  fireEvent.change(screen.getByLabelText(/Destino/), { target: { value: destination } })
  fireEvent.click(screen.getByRole('button', { name: /Fecha de salida:/ }))
  const selected = new Date(`${date}T00:00:00`)
  fireEvent.click(screen.getByRole('button', {
    name: selected.toLocaleDateString('es-CO', { day: 'numeric', month: 'long', year: 'numeric' }),
  }))
}

const submit = () => fireEvent.click(screen.getByRole('button', { name: /Buscar viajes/ }))

beforeEach(() => {
  mocks.search.mockReset()
  mocks.cities.mockReset()
  mocks.cities.mockResolvedValue([])
  mocks.routes.mockReset()
  mocks.routes.mockResolvedValue([])
  Element.prototype.scrollIntoView = vi.fn()
})

afterEach(cleanup)

describe('Home: presentación', () => {
  it('muestra el título, el buscador y los destinos destacados', () => {
    setup()

    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(/Tu próximo viaje\s*empieza aquí\./)
    expect(screen.getByText('Transporte intermunicipal')).toBeInTheDocument()
    expect(screen.queryByText(/Encuentra rutas, compara horarios/)).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /Busca tu viaje/ })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Destinos destacados' })).toBeInTheDocument()
    expect(screen.queryByText('Explora Colombia')).not.toBeInTheDocument()
    expect(screen.queryByText('Explorar destinos')).not.toBeInTheDocument()
    expect(screen.queryByText(/Rutas populares, nuevos lugares/)).not.toBeInTheDocument()
    expect(screen.queryByText(/Viaja por Colombia de manera sencilla/)).not.toBeInTheDocument()
    expect(screen.getByLabelText(/Origen/)).toBeRequired()
    expect(screen.getByLabelText(/Destino/)).toBeRequired()
  })

  it('muestra destinos regionales y llena el formulario', async () => {
    mocks.routes.mockResolvedValue([
      { origen: 'Pamplona', destino: 'C\u00facuta' },
      { origen: 'C\u00facuta', destino: 'Pamplona' },
      { origen: 'Bogot\u00e1', destino: 'Medell\u00edn' },
    ])

    setup()

    const card = await screen.findByRole('button', { name: 'C\u00facuta' })
    expect(screen.queryByRole('button', { name: 'Medell\u00edn' })).not.toBeInTheDocument()

    fireEvent.click(card)

    expect(screen.getByLabelText(/Origen/)).toHaveValue('Pamplona')
    expect(screen.getByLabelText(/Destino/)).toHaveValue('C\u00facuta')
  })
})

describe('Home: buscador', () => {
  it('abre el calendario de cristal y permite seleccionar una fecha', () => {
    setup()
    fireEvent.click(screen.getByRole('button', { name: /Fecha de salida:/ }))
    expect(screen.getByRole('dialog', { name: 'Seleccionar fecha de viaje' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Mañana' })).toBeInTheDocument()

    const futureDate = new Date()
    futureDate.setDate(futureDate.getDate() + 2)
    const dateLabel = futureDate.toLocaleDateString('es-CO', { day: 'numeric', month: 'long', year: 'numeric' })
    fireEvent.click(screen.getByRole('button', { name: dateLabel }))

    expect(screen.queryByRole('dialog', { name: 'Seleccionar fecha de viaje' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Fecha de salida:/ })).toHaveTextContent(
      futureDate.toLocaleDateString('es-CO', { day: 'numeric', month: 'short', year: 'numeric' }),
    )
  })

  it('intercambia origen y destino', () => {
    setup()
    fill('Bogotá', 'Medellín')

    fireEvent.click(screen.getAllByRole('button', { name: 'Intercambiar origen y destino' })[0])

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
    await screen.findByText((_, element) => element?.textContent?.trim() === '1 viaje encontrado')

    fireEvent.change(screen.getByLabelText(/Destino/), { target: { value: 'Cali' } })

    expect(screen.queryByText((_, element) => element?.textContent?.trim() === '1 viaje encontrado')).not.toBeInTheDocument()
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

  it('conserva la ruta y fecha de la búsqueda al seleccionar una salida', async () => {
    const selected = vi.fn()
    mocks.search.mockResolvedValue([trip()])
    render(<Home choose={selected} />)
    fill('Bogotá', 'Medellín')
    submit()

    fireEvent.click(await screen.findByRole('button', { name: /Seleccionar/ }))

    expect(selected).toHaveBeenCalledWith(trip(), {
      origin: 'Bogotá',
      destination: 'Medellín',
      date: day(departure),
    })
  })

  it('usa el singular cuando hay un solo viaje', async () => {
    mocks.search.mockResolvedValue([trip()])
    setup()
    fill('Bogotá', 'Medellín')

    submit()

    expect(await screen.findByText((_, element) => element?.textContent?.trim() === '1 viaje encontrado')).toBeInTheDocument()
  })

  it('muestra un mensaje cuando no hay viajes', async () => {
    mocks.search.mockResolvedValue([])
    setup()
    fill('Bogotá', 'Medellín')

    submit()

    expect(await screen.findByRole('heading', { name: 'Sin viajes disponibles' })).toBeInTheDocument()
    expect(screen.getByText('0 viajes encontrados')).toBeInTheDocument()
    expect(screen.getByText(/Prueba otra fecha o intercambia el origen y el destino/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Probar otra fecha/ })).toBeInTheDocument()
    expect(within(screen.getByRole('status')).getByRole('button', { name: /Intercambiar origen y destino/ })).toBeInTheDocument()
  })

  it('intercambia la ruta desde el estado vacío y vuelve a consultar', async () => {
    mocks.search.mockResolvedValueOnce([]).mockResolvedValueOnce([trip({ origin: 'Medellín', destination: 'Bogotá' })])
    setup()
    fill('Bogotá', 'Medellín')
    submit()

    const emptyState = await screen.findByRole('status')
    fireEvent.click(within(emptyState).getByRole('button', { name: /Intercambiar origen y destino/ }))

    await waitFor(() => expect(mocks.search).toHaveBeenCalledTimes(2))
    expect(await screen.findByText('1 viaje encontrado')).toBeInTheDocument()
    expect(mocks.search).toHaveBeenLastCalledWith({
      origin: 'Medellín',
      destination: 'Bogotá',
      date: day(departure),
    })
    expect(screen.getByLabelText(/Origen/)).toHaveValue('Medellín')
    expect(screen.getByLabelText(/Destino/)).toHaveValue('Bogotá')
  })

  it('enfoca el selector de fecha desde el estado vacío', async () => {
    mocks.search.mockResolvedValue([])
    setup()
    fill('Bogotá', 'Medellín')
    submit()

    fireEvent.click(await screen.findByRole('button', { name: /Probar otra fecha/ }))

    expect(screen.getByRole('dialog', { name: 'Seleccionar fecha de viaje' })).toBeInTheDocument()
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

    expect(choose).toHaveBeenCalledWith(t, {
      origin: 'Bogotá',
      destination: 'Medellín',
      date: day(departure),
    })
  })

  it('muestra sugerencias de ciudades filtradas al enfocar el origen', async () => {
    mocks.cities.mockResolvedValue(['Bogotá', 'Cali'])
    render(<Home choose={() => {}} />)

    const origin = screen.getByLabelText(/Origen/)
    fireEvent.focus(origin)

    expect(await screen.findByRole('option', { name: /Ábrego/ })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: /Arboledas/ })).toBeInTheDocument()
    expect(screen.queryByRole('option', { name: /Bogotá/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('option', { name: /^Cali$/ })).not.toBeInTheDocument()
  })
})
