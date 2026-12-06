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

const cupoVisitante = (restantes = 7) => ({
  tipo: 'VISITANTE' as const,
  hora: { usadas: 0, limite: 2, restantes: 2, reinicia_en_segundos: 3600 },
  dia: { usadas: 7 - restantes, limite: 7, restantes, reinicia_en_segundos: 0 },
  modo: 'modelo' as const,
})

const token = async () => 'jwt'

beforeEach(() => {
  mocks.cupo.mockReset()
  mocks.conversaciones.mockReset()
  mocks.enviar.mockReset()
})

afterEach(() => cleanup())

async function abrir() {
  render(<Assistant registered={false} />)
  fireEvent.click(screen.getByRole('button', { name: /Asistente/ }))
  await waitFor(() => expect(mocks.cupo).toHaveBeenCalled())
}

describe('Assistant · visitantes y cupo', () => {
  it('permite consultar a un visitante sin pedir sesión y sin historial', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante())

    await abrir()

    expect(mocks.cupo).toHaveBeenCalledWith(undefined)
    expect(screen.getByText(/Te quedan 2 consultas esta hora y 7 hoy/)).toBeInTheDocument()
    expect(screen.getAllByRole('status').filter((node) => node.textContent?.includes('consultas')).length).toBe(1)
    expect(screen.getByText(/Modo visitante/)).toBeInTheDocument()
    expect(screen.queryByLabelText('Historial')).not.toBeInTheDocument()
    expect(screen.getByLabelText('Consulta al asistente')).toBeEnabled()
  })

  it('muestra un mensaje claro y bloquea el envío al agotar el cupo diario', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante(0))

    await abrir()

    expect(
      screen.getByText(/Alcanzaste tu límite diario de consultas/),
    ).toBeInTheDocument()
    expect(screen.getByLabelText('Consulta al asistente')).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Enviar consulta' })).toBeDisabled()
  })

  it('muestra el historial y usa el cupo del usuario registrado', async () => {
    mocks.conversaciones.mockResolvedValue([])
    mocks.cupo.mockResolvedValue({
      ...cupoVisitante(20),
      tipo: 'REGISTRADO',
      dia: { usadas: 0, limite: 20, restantes: 20, reinicia_en_segundos: 0 },
    })

    render(<Assistant registered token={token} />)
    fireEvent.click(screen.getByRole('button', { name: /Asistente/ }))
    await waitFor(() => expect(mocks.conversaciones).toHaveBeenCalledWith(token))

    expect(screen.getByLabelText('Historial')).toBeInTheDocument()
    expect(screen.getByText(/Te quedan 2 consultas esta hora y 20 hoy/)).toBeInTheDocument()
  })
})
