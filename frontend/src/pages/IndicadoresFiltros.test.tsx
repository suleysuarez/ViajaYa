// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen, fireEvent, waitFor } from '@testing-library/react'
import { IndicadoresFiltros } from './IndicadoresFiltros'
import { apiRequest } from '../services/api'

vi.mock('../services/api', () => ({
  apiRequest: vi.fn(),
}))

const token = async () => 'test-token'

afterEach(cleanup)

beforeEach(() => {
  vi.resetAllMocks()

  vi.mocked(apiRequest).mockImplementation(async (path) => {
    if (path.endsWith('/rutas')) {
      return [{ id_ruta: 1, origen: 'Pamplona', destino: 'Cucuta' }]
    }

    if (path.endsWith('/buses')) {
      return [{ id_bus: 1, placa: 'ABC123' }]
    }

    if (path.endsWith('/conductores')) {
      return [{ id_conductor: 1, nombre: 'Conductor de prueba' }]
    }

    return []
  })
})

async function openFilters() {
  render(<IndicadoresFiltros token={token} />)

  fireEvent.click(screen.getByRole('button', {
    name: /Filtros avanzados/i,
  }))

  await waitFor(() => {
    expect(screen.getByLabelText('Ruta')).toBeEnabled()
  })
}

describe('A1 - Filtros avanzados', () => {
  it('inicia con el panel cerrado', () => {
    render(<IndicadoresFiltros token={token} />)

    expect(screen.getByLabelText,).toBeDefined()
    expect(screen.queryByLabelText('Ruta')).not.toBeInTheDocument()
    expect(apiRequest).not.toHaveBeenCalled()
  })

  it('carga los tres catalogos al abrir el panel', async () => {
    await openFilters()

    expect(apiRequest).toHaveBeenCalledTimes(3)
    expect(screen.getByRole('option', { name: /Pamplona/ }))
      .toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'ABC123' }))
      .toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Conductor de prueba' }))
      .toBeInTheDocument()
  })

  it('permite seleccionar y limpiar filtros', async () => {
    await openFilters()

    const route = screen.getByLabelText('Ruta')
    const bus = screen.getByLabelText('Bus')

    fireEvent.change(route, { target: { value: '1' } })
    fireEvent.change(bus, { target: { value: '1' } })

    expect(route).toHaveValue('1')
    expect(bus).toHaveValue('1')

    fireEvent.click(screen.getByRole('button', {
      name: /Limpiar filtros/i,
    }))

    expect(route).toHaveValue('')
    expect(bus).toHaveValue('')
  })

  it('permite cambiar la agrupacion', async () => {
    await openFilters()

    const group = screen.getByLabelText('Agrupar por')

    fireEvent.change(group, { target: { value: 'mes' } })

    expect(group).toHaveValue('mes')
  })

  it('mantiene deshabilitada la aplicacion de filtros', async () => {
    await openFilters()

    expect(screen.getByRole('button', {
      name: /Aplicar filtros/i,
    })).toBeDisabled()
  })

  it('permite cerrar el panel', async () => {
    await openFilters()

    fireEvent.click(screen.getByRole('button', {
      name: /Filtros avanzados/i,
    }))

    expect(screen.queryByLabelText('Ruta')).not.toBeInTheDocument()
  })
})
