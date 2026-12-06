// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Home } from './Home'
import { accessibilityViolations, describeViolations } from '../test-utils/axe'
import type { Trip } from '../types/travel'

const mocks = vi.hoisted(() => ({ search: vi.fn(), cities: vi.fn(), routes: vi.fn() }))

vi.mock('../services/api', () => ({
  travelApi: { search: mocks.search, cities: mocks.cities, routes: mocks.routes },
}))

const departure = Date.now() + 2 * 86400000

const trip: Trip = {
  id: '1',
  origin: 'Cúcuta',
  destination: 'Pamplona',
  departure,
  arrival: departure + 2 * 3600000,
  price: 30000,
  bus: 'ABC123',
  driver: '',
  capacity: 40,
  available: 12,
}

const origin = () => screen.getByRole('combobox', { name: 'Origen' })
const destination = () => screen.getByRole('combobox', { name: 'Destino' })

async function openCities() {
  render(<Home choose={() => {}} />)
  await waitFor(() => expect(mocks.cities).toHaveBeenCalled())
  fireEvent.focus(origin())
  await screen.findByRole('listbox', { name: 'Ciudades de origen' })
}

beforeEach(() => {
  mocks.search.mockReset().mockResolvedValue([trip])
  mocks.cities.mockReset().mockResolvedValue(['Cúcuta', 'Ocaña', 'Pamplona'])
  mocks.routes.mockReset().mockResolvedValue([])
  Element.prototype.scrollIntoView = vi.fn()
})

afterEach(cleanup)

describe('Home · accesibilidad automática (axe)', () => {
  it('la pantalla inicial no tiene violaciones', async () => {
    render(<Home choose={() => {}} />)
    await waitFor(() => expect(mocks.cities).toHaveBeenCalled())

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('con la lista de ciudades abierta no tiene violaciones', async () => {
    await openCities()

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('con el calendario abierto no tiene violaciones', async () => {
    render(<Home choose={() => {}} />)
    fireEvent.click(screen.getByRole('button', { name: /Fecha de salida:/ }))
    await screen.findByRole('dialog', { name: 'Seleccionar fecha de viaje' })

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('con resultados, error y sin viajes no tiene violaciones', async () => {
    render(<Home choose={() => {}} />)
    fireEvent.change(origin(), { target: { value: 'Cúcuta' } })
    fireEvent.change(destination(), { target: { value: 'Pamplona' } })
    fireEvent.click(screen.getByRole('button', { name: /Buscar viajes/ }))
    await screen.findByText(/1 viaje encontrado/)
    expect(await accessibilityViolations(), 'con resultados').toEqual([])

    mocks.search.mockResolvedValue([])
    fireEvent.change(destination(), { target: { value: 'Ocaña' } })
    fireEvent.click(screen.getByRole('button', { name: /Buscar viajes/ }))
    await screen.findByText('Sin viajes disponibles')
    expect(await accessibilityViolations(), 'sin viajes').toEqual([])

    mocks.search.mockRejectedValue(new Error('No se pudo consultar la programación. Intenta más tarde.'))
    fireEvent.change(destination(), { target: { value: 'Pamplona' } })
    fireEvent.click(screen.getByRole('button', { name: /Buscar viajes/ }))
    await screen.findByText(/No se pudo consultar la programación/)
    expect(await accessibilityViolations(), 'con error').toEqual([])
  })
})

describe('Home · teclado y etiquetas', () => {
  it('los campos de ciudad tienen un nombre propio, sin arrastrar el texto de las sugerencias', async () => {
    await openCities()

    expect(origin()).toHaveAccessibleName('Origen')
    expect(destination()).toHaveAccessibleName('Destino')
  })

  it('las flechas recorren las ciudades y Enter elige la activa sin sacar el foco del campo', async () => {
    await openCities()
    origin().focus()

    fireEvent.keyDown(origin(), { key: 'ArrowDown' })
    fireEvent.keyDown(origin(), { key: 'ArrowDown' })

    const options = screen.getAllByRole('option')
    expect(options[1]).toHaveAttribute('aria-selected', 'true')
    expect(origin()).toHaveAttribute('aria-activedescendant', options[1].id)
    expect(document.activeElement).toBe(origin())

    const chosen = options[1].textContent

    fireEvent.keyDown(origin(), { key: 'Enter' })

    expect(origin()).toHaveValue(chosen)
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
  })

  it('la flecha hacia arriba parte desde la última ciudad', async () => {
    await openCities()

    fireEvent.keyDown(origin(), { key: 'ArrowUp' })

    const options = screen.getAllByRole('option')
    expect(options[options.length - 1]).toHaveAttribute('aria-selected', 'true')
  })

  it('Esc cierra la lista de ciudades', async () => {
    await openCities()

    fireEvent.keyDown(origin(), { key: 'Escape' })

    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
    expect(origin()).toHaveAttribute('aria-expanded', 'false')
  })

  it('las opciones de la lista no son paradas de Tab (el foco no se pierde al cerrarse)', async () => {
    await openCities()

    for (const option of screen.getAllByRole('option')) {
      expect(option).toHaveAttribute('tabindex', '-1')
    }
    expect(screen.getByRole('listbox')).toHaveAttribute('tabindex', '-1')
  })

  it('Enter sin una ciudad activa no elige nada por accidente', async () => {
    await openCities()
    fireEvent.change(origin(), { target: { value: 'Pa' } })

    fireEvent.keyDown(origin(), { key: 'Enter' })

    expect(origin()).toHaveValue('Pa')
  })

  it('el botón de fecha incluye en su nombre el texto que se ve', () => {
    render(<Home choose={() => {}} />)
    const button = screen.getByRole('button', { name: /Fecha de salida:/ })
    const visible = button.querySelector('span')!.textContent!

    expect(button.getAttribute('aria-label')).toContain(visible)
  })

  it('Esc cierra el calendario y devuelve el foco al botón de la fecha', async () => {
    render(<Home choose={() => {}} />)
    const button = screen.getByRole('button', { name: /Fecha de salida:/ })
    fireEvent.click(button)
    const calendar = await screen.findByRole('dialog', { name: 'Seleccionar fecha de viaje' })

    fireEvent.keyDown(calendar, { key: 'Escape' })

    expect(screen.queryByRole('dialog', { name: 'Seleccionar fecha de viaje' })).not.toBeInTheDocument()
    expect(document.activeElement).toBe(button)
    expect(button).toHaveAttribute('aria-expanded', 'false')
  })

  it('el cambio de ciudades y la búsqueda se alcanzan con el teclado (son botones reales)', () => {
    render(<Home choose={() => {}} />)

    expect(screen.getByRole('button', { name: 'Intercambiar origen y destino' }).tagName).toBe('BUTTON')
    expect(screen.getByRole('button', { name: /Buscar viajes/ }).tagName).toBe('BUTTON')
  })

  it('los resultados se anuncian a los lectores de pantalla', async () => {
    render(<Home choose={() => {}} />)
    fireEvent.change(origin(), { target: { value: 'Cúcuta' } })
    fireEvent.change(destination(), { target: { value: 'Pamplona' } })
    fireEvent.click(screen.getByRole('button', { name: /Buscar viajes/ }))

    const count = await screen.findByText(/1 viaje encontrado/)

    expect(count.closest('[aria-live]')).not.toBeNull()
  })
})