// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Perfil } from './Perfil'
import { accessibilityViolations, describeViolations } from '../test-utils/axe'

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

const token = async () => 'jwt'

const me = {
  nombre: 'Ana',
  apellido: 'Pérez',
  correo: 'ana@correo.com',
  telefono: null,
  tipo_documento: null,
  num_documento: null,
  puntos_acumulados: 42,
}

beforeEach(() => {
  mocks.apiRequest.mockReset()
  mocks.apiRequest.mockImplementation(async (path: string) => (path === '/acceso/me' ? me : []))
})

afterEach(cleanup)

describe('Perfil · accesibilidad automática (axe)', () => {
  it('el perfil cargado no tiene violaciones y tiene un único título principal', async () => {
    render(<Perfil token={token} />)
    await screen.findByText('42')

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1)
  })

  it('con errores por campo no tiene violaciones', async () => {
    render(<Perfil token={token} />)
    await screen.findByText('42')

    fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '12' } })
    fireEvent.change(screen.getByLabelText('Número de documento'), { target: { value: '12' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))
    await screen.findAllByRole('alert')

    const violations = await accessibilityViolations()

    expect(violations, describeViolations(violations)).toEqual([])
  })

  it('los títulos bajan de nivel sin saltos (h1 → h2)', async () => {
    render(<Perfil token={token} />)
    await screen.findByText('42')

    const levels = screen.getAllByRole('heading').map((h) => Number(h.tagName[1]))

    expect(levels[0]).toBe(1)
    levels.slice(1).forEach((level, i) => expect(level - levels[i]).toBeLessThanOrEqual(1))
  })

  it('el error de un campo se anuncia y se enlaza al campo', async () => {
    render(<Perfil token={token} />)
    await screen.findByText('42')

    fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '12' } })
    fireEvent.click(screen.getByRole('button', { name: /guardar cambios/i }))

    const alert = (await screen.findAllByRole('alert'))[0]
    const field = screen.getByLabelText('Teléfono')

    expect(field).toHaveAttribute('aria-invalid', 'true')
    expect(field).toHaveAccessibleDescription(alert.textContent ?? '')
  })
})