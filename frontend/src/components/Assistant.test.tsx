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

async function abrirVisitante() {
  render(<Assistant registered={false} />)
  fireEvent.click(screen.getByRole('button', { name: /Asistente/ }))
  await waitFor(() => expect(mocks.cupo).toHaveBeenCalled())
}

describe('Assistant · rediseño y límites', () => {
  it('permite consultar como visitante y no muestra historial', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante())
    await abrirVisitante()

    expect(mocks.cupo).toHaveBeenCalledWith(undefined)
    expect(mocks.conversaciones).not.toHaveBeenCalled()
    expect(screen.getByText('Modo visitante · sin historial')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Crea tu cuenta para tener más consultas y guardar tu historial.' })).toBeInTheDocument()
    expect(screen.getByLabelText('Consulta al asistente')).toBeEnabled()
  })

  it('bloquea el envío al agotar el cupo diario', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante(0))
    await abrirVisitante()

    expect(screen.getByLabelText('Consulta al asistente')).toBeDisabled()
    expect(screen.getByLabelText('Consulta al asistente')).toHaveAttribute('placeholder', 'Sin consultas disponibles')
    expect(screen.getByRole('button', { name: 'Enviar consulta' })).toBeDisabled()
  })

  it('muestra historial al expandir para un cliente registrado', async () => {
    mocks.conversaciones.mockResolvedValue([])
    mocks.cupo.mockResolvedValue({
      ...cupoVisitante(7),
      tipo: 'REGISTRADO',
      dia: { usadas: 0, limite: 25, restantes: 25, reinicia_en_segundos: 0 },
    })

    render(<Assistant registered token={token} />)
    fireEvent.click(screen.getByRole('button', { name: /Asistente/ }))
    await waitFor(() => expect(mocks.conversaciones).toHaveBeenCalledWith(token))
    fireEvent.click(screen.getByRole('button', { name: 'Expandir asistente' }))

    expect(screen.getByText('Historial reciente')).toBeInTheDocument()\n    expect(screen.queryByRole('link', { name: /cuenta|registr/i })).not.toBeInTheDocument()\n    expect(screen.getByText('Te quedan 2 consultas esta hora y 25 hoy.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Nueva conversación' })).toBeInTheDocument()
    expect(screen.getByText('Las conversaciones se conservan 30 días.')).toBeInTheDocument()
  })
})
