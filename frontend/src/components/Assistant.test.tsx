// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Assistant } from './Assistant'

const mocks = vi.hoisted(() => ({
  conversaciones: vi.fn(),
  crearConversacion: vi.fn(),
  eliminarConversacion: vi.fn(),
  mensajes: vi.fn(),
  cupo: vi.fn(),
  enviar: vi.fn(),
}))

vi.mock('../services/api', () => ({ asistenteApi: mocks }))

const token = async () => 'jwt'

const cupo = (hora: number, dia: number, espera = 0) => ({
  tipo: 'REGISTRADO',
  modo: 'modelo',
  hora: { usadas: 0, limite: 10, restantes: hora, reinicia_en_segundos: espera },
  dia: { usadas: 0, limite: 30, restantes: dia, reinicia_en_segundos: 0 },
})

async function abrir() {
  render(<Assistant demo={false} registered token={token} />)
  fireEvent.click(screen.getByRole('button', { name: /^asistente$/i }))
  await waitFor(() => expect(mocks.cupo).toHaveBeenCalled())
}

beforeEach(() => {
  Object.values(mocks).forEach((m) => m.mockReset())
  mocks.conversaciones.mockResolvedValue([
    { id_conversacion: 7, titulo: 'Viaje a Cúcuta', creado_en: '', actualizado_en: '' },
  ])
  mocks.cupo.mockResolvedValue(cupo(3, 12))
})

afterEach(() => cleanup())

describe('Asistente · aviso y cupo', () => {
  it('indica que solo responde sobre viajes, que son estimaciones y que no compra ni cancela', async () => {
    await abrir()

    expect(screen.getByText(/solo responde sobre viajes/i)).toBeInTheDocument()
    expect(screen.getByText(/estimaciones basadas en datos históricos/i)).toBeInTheDocument()
    expect(screen.getByText(/no se puede comprar ni cancelar/i)).toBeInTheDocument()
  })

  it('muestra el cupo restante', async () => {
    await abrir()

    expect(await screen.findByText('Te quedan 3 consultas esta hora y 12 hoy.')).toBeInTheDocument()
  })

  it('con el cupo agotado bloquea el envío y explica cuándo vuelve', async () => {
    mocks.cupo.mockResolvedValue(cupo(0, 12, 720))

    await abrir()

    expect(await screen.findByText(/límite de consultas por hora.*12 min/)).toBeInTheDocument()
    expect(screen.getByLabelText('Consulta al asistente')).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Enviar consulta' })).toBeDisabled()
  })

  it('un 429 al enviar muestra el mensaje del backend y vuelve a consultar el cupo', async () => {
    mocks.enviar.mockRejectedValue(new Error('Límite de consultas alcanzado. Intenta en 12 min.'))

    await abrir()
    fireEvent.change(screen.getByLabelText('Consulta al asistente'), { target: { value: 'hola' } })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar consulta' }))

    expect((await screen.findAllByText(/Intenta en 12 min/)).length).toBeGreaterThan(0)
    await waitFor(() => expect(mocks.cupo.mock.calls.length).toBeGreaterThan(1))
  })
})

describe('Asistente · conversaciones (B10)', () => {
  it('«Nueva conversación» no crea nada en el servidor hasta el primer mensaje', async () => {
    await abrir()

    fireEvent.click(screen.getByRole('button', { name: 'Nueva conversación' }))
    expect(mocks.crearConversacion).not.toHaveBeenCalled()

    fireEvent.change(screen.getByLabelText('Historial'), { target: { value: '' } })
    expect(mocks.crearConversacion).not.toHaveBeenCalled()
    expect(mocks.mensajes).not.toHaveBeenCalled()
  })

  it('pide confirmación antes de eliminar y no borra si se cancela', async () => {
    mocks.mensajes.mockResolvedValue([])
    const confirmar = vi.spyOn(window, 'confirm').mockReturnValue(false)

    await abrir()
    fireEvent.change(await screen.findByLabelText('Historial'), { target: { value: '7' } })
    fireEvent.click(await screen.findByRole('button', { name: 'Eliminar conversación' }))

    expect(confirmar).toHaveBeenCalled()
    expect(mocks.eliminarConversacion).not.toHaveBeenCalled()
  })

  it('elimina la conversación cuando se confirma', async () => {
    mocks.mensajes.mockResolvedValue([])
    mocks.eliminarConversacion.mockResolvedValue(undefined)
    vi.spyOn(window, 'confirm').mockReturnValue(true)

    await abrir()
    fireEvent.change(await screen.findByLabelText('Historial'), { target: { value: '7' } })
    fireEvent.click(await screen.findByRole('button', { name: 'Eliminar conversación' }))

    await waitFor(() => expect(mocks.eliminarConversacion).toHaveBeenCalledWith(7, token))
  })
})
