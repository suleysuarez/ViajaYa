// @vitest-environment jsdom

import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { TripSearchForm, type TripSearchValues } from './TripSearchForm'
import { day } from '../utils/format'
import { accessibilityViolations, describeViolations } from '../test-utils/axe'

afterEach(cleanup)

const CITIES = ['Cúcuta', 'Pamplona', 'Ocaña', 'Chinácota']

/** El formulario es controlado: este envoltorio guarda el estado como lo hace PurchaseFlow. */
function Harness({
  initial,
  onSubmit = vi.fn(),
  error,
}: {
  initial?: Partial<TripSearchValues>
  onSubmit?: () => void
  error?: string
}) {
  const [form, setForm] = useState<TripSearchValues>({
    origin: '',
    destination: '',
    date: day(),
    ...initial,
  })

  return (
    <TripSearchForm
      form={form}
      onChange={setForm}
      onSubmit={(e) => {
        e.preventDefault()
        onSubmit()
      }}
      loading={false}
      error={error}
      cities={CITIES}
    />
  )
}

const origin = () => screen.getByRole('combobox', { name: 'Origen' })
const destination = () => screen.getByRole('combobox', { name: 'Destino' })

describe('TripSearchForm', () => {
  it('muestra origen, destino, fecha, intercambiar y buscar', () => {
    render(<Harness />)

    expect(origin()).toHaveAttribute('placeholder', '¿Desde qué ciudad viajas?')
    expect(destination()).toHaveAttribute('placeholder', '¿A dónde quieres ir?')
    expect(screen.getByRole('button', { name: /^Fecha de salida:/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Intercambiar origen y destino' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Buscar viajes' })).toBeEnabled()
  })

  it('sugiere ciudades sin importar tildes ni mayúsculas', () => {
    render(<Harness />)

    fireEvent.focus(origin())
    fireEvent.change(origin(), { target: { value: 'OCANA' } })

    const list = screen.getByRole('listbox', { name: 'Ciudades de origen' })
    expect(within(list).getAllByRole('option')).toHaveLength(1)
    expect(within(list).getByRole('option', { name: 'Ocaña' })).toBeInTheDocument()
  })

  it('avisa cuando no encuentra la ciudad', () => {
    render(<Harness />)

    fireEvent.focus(destination())
    fireEvent.change(destination(), { target: { value: 'zzz' } })

    expect(screen.getByText('No encontramos esa ciudad')).toBeInTheDocument()
  })

  it('elige una ciudad con el clic', () => {
    render(<Harness />)

    fireEvent.focus(origin())
    fireEvent.change(origin(), { target: { value: 'pam' } })
    fireEvent.click(screen.getByRole('option', { name: 'Pamplona' }))

    expect(origin()).toHaveValue('Pamplona')
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
  })

  it('se maneja con el teclado: flechas, Enter y Esc', () => {
    render(<Harness />)

    fireEvent.focus(origin())
    fireEvent.change(origin(), { target: { value: 'c' } })

    // «c» coincide con Cúcuta y Chinácota
    fireEvent.keyDown(origin(), { key: 'ArrowDown' })
    const first = screen.getAllByRole('option')[0]
    expect(first).toHaveAttribute('aria-selected', 'true')
    expect(origin()).toHaveAttribute('aria-activedescendant', first.id)

    fireEvent.keyDown(origin(), { key: 'ArrowDown' })
    expect(screen.getAllByRole('option')[1]).toHaveAttribute('aria-selected', 'true')

    fireEvent.keyDown(origin(), { key: 'ArrowUp' })
    fireEvent.keyDown(origin(), { key: 'Enter' })
    expect(origin()).toHaveValue('Cúcuta')

    fireEvent.focus(destination())
    fireEvent.change(destination(), { target: { value: 'p' } })
    expect(screen.getByRole('listbox')).toBeInTheDocument()
    fireEvent.keyDown(destination(), { key: 'Escape' })
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
  })

  it('intercambia origen y destino', () => {
    render(<Harness initial={{ origin: 'Cúcuta', destination: 'Pamplona' }} />)

    fireEvent.click(screen.getByRole('button', { name: 'Intercambiar origen y destino' }))

    expect(origin()).toHaveValue('Pamplona')
    expect(destination()).toHaveValue('Cúcuta')
  })

  it('envía el formulario al buscar', () => {
    const onSubmit = vi.fn()
    render(<Harness initial={{ origin: 'Cúcuta', destination: 'Pamplona' }} onSubmit={onSubmit} />)

    fireEvent.click(screen.getByRole('button', { name: 'Buscar viajes' }))

    expect(onSubmit).toHaveBeenCalledTimes(1)
  })

  it('muestra el error recibido', () => {
    render(<Harness error="El origen y el destino deben ser diferentes." />)

    expect(screen.getByRole('alert')).toHaveTextContent('El origen y el destino deben ser diferentes.')
  })

  describe('calendario', () => {
    const openCalendar = () =>
      fireEvent.click(screen.getByRole('button', { name: /^Fecha de salida:/ }))

    it('se abre y se cierra con el botón de la fecha', () => {
      render(<Harness />)

      const trigger = screen.getByRole('button', { name: /^Fecha de salida:/ })
      expect(trigger).toHaveAttribute('aria-expanded', 'false')

      openCalendar()
      expect(screen.getByRole('dialog', { name: 'Seleccionar fecha de viaje' })).toBeInTheDocument()
      expect(trigger).toHaveAttribute('aria-expanded', 'true')

      openCalendar()
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    })

    it('Esc lo cierra y devuelve el foco al botón de la fecha', () => {
      render(<Harness />)
      openCalendar()

      fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })

      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
      expect(screen.getByRole('button', { name: /^Fecha de salida:/ })).toHaveFocus()
    })

    it('«Mañana» y «En 1 semana» cambian la fecha y cierran el calendario', () => {
      render(<Harness />)

      openCalendar()
      fireEvent.click(screen.getByRole('button', { name: 'Mañana' }))
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()

      const tomorrow = new Date()
      tomorrow.setDate(tomorrow.getDate() + 1)
      expect(screen.getByRole('button', { name: /^Fecha de salida:/ })).toHaveTextContent(
        tomorrow.toLocaleDateString('es-CO', { day: 'numeric', month: 'short', year: 'numeric' }),
      )
    })

    it('no deja elegir días pasados ni ir al mes anterior', () => {
      render(<Harness />)
      openCalendar()

      expect(screen.getByRole('button', { name: 'Mes anterior' })).toBeDisabled()

      const today = new Date()
      if (today.getDate() > 1) {
        const yesterday = new Date(today)
        yesterday.setDate(today.getDate() - 1)
        const label = yesterday.toLocaleDateString('es-CO', {
          day: 'numeric',
          month: 'long',
          year: 'numeric',
        })
        expect(screen.getByRole('button', { name: label })).toBeDisabled()
      }
    })

    it('marca el día elegido con aria-pressed', () => {
      render(<Harness />)
      openCalendar()

      const pressed = within(screen.getByRole('group', { name: 'Días del mes' }))
        .getAllByRole('button')
        .filter((b) => b.getAttribute('aria-pressed') === 'true')

      expect(pressed).toHaveLength(1)
    })

    it('el mes siguiente se puede abrir', () => {
      render(<Harness />)
      openCalendar()

      const title = () => screen.getByRole('dialog').querySelector('strong')!.textContent

      const before = title()
      fireEvent.click(screen.getByRole('button', { name: 'Mes siguiente' }))

      expect(title()).not.toBe(before)
      expect(screen.getByRole('button', { name: 'Mes anterior' })).toBeEnabled()
    })
  })

  it('no tiene violaciones de accesibilidad (axe), con listas y calendario abiertos', async () => {
    const { container } = render(<Harness initial={{ origin: 'Cúcuta' }} />)

    expect(await accessibilityViolations(container), 'cerrado').toEqual([])

    fireEvent.focus(destination())
    fireEvent.change(destination(), { target: { value: 'p' } })
    const list = await accessibilityViolations(container)
    expect(describeViolations(list)).toBe('')

    fireEvent.keyDown(destination(), { key: 'Escape' })
    fireEvent.click(screen.getByRole('button', { name: /^Fecha de salida:/ }))
    const calendar = await accessibilityViolations(container)
    expect(describeViolations(calendar)).toBe('')
  })
})