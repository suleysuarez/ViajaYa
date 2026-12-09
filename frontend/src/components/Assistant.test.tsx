// Modificado por: Suley.
// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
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
afterEach(() => {
  vi.useRealTimers()
  cleanup()
})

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

  it('muestra la tarjeta de personalidad y el estado disponible', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante())
    await abrirVisitante()

    const tarjeta = screen.getByRole('region', { name: 'Asistente ViajaYa' })
    expect(tarjeta).toHaveTextContent('Asistente ViajaYa')
    expect(tarjeta).toHaveTextContent('Tu compañero de viaje')
    expect(tarjeta).toHaveTextContent('Estoy aquí para ayudarte a descubrir rutas, consultar viajes y encontrar tu próximo destino.')
    expect(screen.getByText('Disponible ahora').closest('[role="status"]')).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Viajes de mañana a Cúcuta' })).toBeEnabled()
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

    expect(screen.getByText('Historial reciente')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /cuenta|registr/i })).not.toBeInTheDocument()
    expect(screen.getByText('Puedes hacer 2 consultas más durante esta hora y 25 consultas más en total hoy.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Nueva conversación' })).toBeInTheDocument()
    expect(screen.getByText('Las conversaciones se conservan 30 días.')).toBeInTheDocument()
  })

  it('quita el indicador y ofrece reintentar si la petición falla', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante())
    mocks.enviar.mockRejectedValue(new Error('No se pudo conectar con el servidor.'))
    await abrirVisitante()

    fireEvent.change(screen.getByLabelText('Consulta al asistente'), {
      target: { value: 'Precio a Bucaramanga' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar consulta' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo conectar con el servidor.')
    expect(screen.queryByText('Estoy consultando los viajes…')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Reintentar/ })).toBeInTheDocument()
    expect(screen.getByText('Precio a Bucaramanga')).toBeInTheDocument()
  })

  it('muestra el error de límite 429 y conserva la pregunta para reintentar', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante())
    mocks.enviar.mockRejectedValue(
      new Error('Alcanzaste el límite. Intenta en 10 min.'),
    )
    await abrirVisitante()

    fireEvent.change(screen.getByLabelText('Consulta al asistente'), {
      target: { value: 'Precio a Bucaramanga' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar consulta' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Intenta en 10 min.')
    expect(screen.getByRole('button', { name: /Reintentar/ })).toBeEnabled()
    expect(screen.queryByText('Estoy consultando los viajes…')).not.toBeInTheDocument()
  })

  it('finaliza el indicador al llegar la respuesta y actualiza el modo básico', async () => {
    const cupoBasico = { ...cupoVisitante(), modo: 'basico' as const }
    mocks.cupo.mockResolvedValue(cupoBasico)
    mocks.enviar.mockImplementation(async (_mensaje, _token, _id, onEvento) => {
      onEvento({
        tipo: 'fin',
        mensaje_id: null,
        texto: 'Pamplona → Bucaramanga desde $38.000',
        origen: 'reglas',
        modo_basico: true,
        viajes_relacionados: [{ origen: 'Pamplona', destino: 'Bucaramanga', precio: 38000 }],
        sugerencias_seguimiento: ['¿Qué horarios tienen esos viajes?'],
        cupo: cupoBasico,
      })
    })
    await abrirVisitante()

    fireEvent.change(screen.getByLabelText('Consulta al asistente'), {
      target: { value: 'Precio a Bucaramanga' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar consulta' }))

    expect(await screen.findByText('Pamplona → Bucaramanga desde $38.000')).toBeInTheDocument()
    expect(screen.getByText('Estás usando el modo básico: respondo con información de rutas y precios, sin estimaciones. Vuelve más tarde para la versión completa.')).toBeInTheDocument()
    expect(screen.queryByText('Estoy consultando los viajes…')).not.toBeInTheDocument()
  })

  it('aborta al vencer el plazo y retira el indicador', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante())
    mocks.enviar.mockImplementation(
      (_mensaje, _token, _id, _onEvento, signal) =>
        new Promise((_resolve, reject) => {
          signal?.addEventListener('abort', () => reject(new DOMException('Abortado', 'AbortError')))
        }),
    )
    await abrirVisitante()
    vi.useFakeTimers()

    fireEvent.change(screen.getByLabelText('Consulta al asistente'), {
      target: { value: 'Precio a Bucaramanga' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar consulta' }))

    await act(async () => {
      vi.advanceTimersByTime(35_000)
    })
    expect(screen.getByRole('alert')).toHaveTextContent('tardó demasiado')
    expect(screen.queryByText('Estoy consultando los viajes…')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Reintentar/ })).toBeInTheDocument()
  })

  it('muestra el aviso de demora después de ocho segundos', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante())
    mocks.enviar.mockImplementation(
      (_mensaje, _token, _id, _onEvento, signal) =>
        new Promise((_resolve, reject) => {
          signal?.addEventListener('abort', () => reject(new DOMException('Abortado', 'AbortError')))
        }),
    )
    await abrirVisitante()
    vi.useFakeTimers()

    fireEvent.change(screen.getByLabelText('Consulta al asistente'), {
      target: { value: 'Precio a Bucaramanga' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar consulta' }))
    await act(async () => {
      vi.advanceTimersByTime(8_000)
    })

    expect(screen.getByText('Esto está tardando más de lo normal…')).toBeInTheDocument()
    expect(screen.getByText('Estoy consultando los viajes…')).toBeInTheDocument()
    await act(async () => {
      screen.getByRole('button', { name: 'Detener respuesta' }).click()
    })
  })

  it('ignora envíos duplicados mientras la primera petición sigue activa', async () => {
    mocks.cupo.mockResolvedValue(cupoVisitante())
    let resolver: (() => void) | undefined
    mocks.enviar.mockImplementation(
      () => new Promise<void>((resolve) => { resolver = resolve }),
    )
    await abrirVisitante()
    fireEvent.change(screen.getByLabelText('Consulta al asistente'), {
      target: { value: 'Precio a Bucaramanga' },
    })
    const formulario = screen.getByLabelText('Consulta al asistente').closest('form')
    if (!formulario) throw new Error('No se encontró el formulario del asistente.')

    fireEvent.submit(formulario)
    fireEvent.submit(formulario)
    expect(mocks.enviar).toHaveBeenCalledTimes(1)

    await act(async () => resolver?.())
  })
})
