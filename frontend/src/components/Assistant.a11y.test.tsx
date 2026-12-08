// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'

const mocks = vi.hoisted(() => ({
  cupo: vi.fn(),
  conversaciones: vi.fn(),
  crearConversacion: vi.fn(),
  mensajes: vi.fn(),
  eliminarConversacion: vi.fn(),
  enviar: vi.fn(),
}))

vi.mock('../services/api', () => ({ asistenteApi: mocks }))

import { Assistant } from './Assistant'
import { accessibilityViolations, describeViolations } from '../test-utils/axe'

beforeEach(() => {
  mocks.cupo.mockReset().mockResolvedValue({
    tipo: 'VISITANTE',
    hora: { usadas: 0, limite: 2, restantes: 2, reinicia_en_segundos: 3600 },
    dia: { usadas: 0, limite: 7, restantes: 7, reinicia_en_segundos: 0 },
    modo: 'modelo',
  })
})

afterEach(cleanup)

describe('Assistant · accesibilidad automática (axe)', () => {
  it('la tarjeta de personalidad y los controles no tienen violaciones', async () => {
    render(<Assistant registered={false} />)
    fireEvent.click(screen.getByRole('button', { name: /Asistente/ }))
    await waitFor(() => expect(mocks.cupo).toHaveBeenCalled())

    expect(screen.getByRole('region', { name: 'Asistente ViajaYa' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Enviar consulta' })).toBeInTheDocument()
    expect(screen.getByLabelText('Consulta al asistente')).toBeInTheDocument()

    const violations = await accessibilityViolations()
    expect(violations, describeViolations(violations)).toEqual([])
  })
})
