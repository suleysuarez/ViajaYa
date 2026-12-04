// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Gestion } from './Gestion'

const mocks = vi.hoisted(() => ({
  apiRequest: vi.fn(),
}))

vi.mock('../services/api', () => ({
  apiRequest: mocks.apiRequest,
}))

const token = async () => 'token-prueba'

beforeEach(() => {
  mocks.apiRequest.mockReset()
})

afterEach(() => {
  cleanup()
})

describe('Panel administrativo', () => {
  it('carga los indicadores del administrador', async () => {
    mocks.apiRequest.mockResolvedValue({
      demanda: [],
      ocupacion_por_viaje: [],
      ingresos: 150000,
      vendidos: 5,
      cancelaciones: 0,
      reembolsos: 0,
      ocupacion_porcentaje: 50,
    })

    render(<Gestion token={token} />)

    expect(
      screen.getByText('Centro de operaciones')
    ).toBeInTheDocument()

    expect(mocks.apiRequest).toHaveBeenCalledWith(
      expect.stringContaining('/venta/admin/kpis'),
      token
    )

    await screen.findByRole('button', { name: /Rutas/i })
  })

  it('permite navegar hacia la gestión de rutas', async () => {
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.includes('/kpis')) {
        return {
          demanda: [],
          ocupacion_por_viaje: [],
        }
      }

      if (path.startsWith('/programacion/admin/listados/rutas?')) {
        return { registros: [{
          id_ruta: 1,
          origen: 'Pamplona',
          destino: 'Cúcuta',
          distancia_km: 75,
          duracion_estimada_min: 120,
          precio_base: 25000,
          estado: 'ACTIVA',
        }],
          total: 1,
          estados: ['ACTIVA'],
          page: 1,
          size: 20,
          total_paginas: 1,
        }
      }

      return []
    })

    render(<Gestion token={token} />)

    fireEvent.click(
      screen.getByRole('button', { name: /^Rutas$/i })
    )

    expect(
      await screen.findByRole('cell', { name: 'Pamplona' })
    ).toBeInTheDocument()

    expect(
      screen.getByRole('cell', { name: 'Cúcuta' })
    ).toBeInTheDocument()

    expect(mocks.apiRequest).toHaveBeenCalledWith(
      expect.stringContaining('/programacion/admin/listados/rutas?'),
      token
    )
  })

  it('maneja errores de conexión con el servidor', async () => {
    mocks.apiRequest.mockRejectedValue(
      new Error('Servidor no disponible')
    )

    render(<Gestion token={token} />)

    const errors = await screen.findAllByText(
      'Servidor no disponible'
    )

    expect(errors.length).toBeGreaterThan(0)
  })
})
