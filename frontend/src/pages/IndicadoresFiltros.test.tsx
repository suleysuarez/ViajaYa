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
  const onApply = vi.fn()

  render(
    <IndicadoresFiltros token={token} onApply={onApply} />
  )

  fireEvent.click(screen.getByRole('button', {
    name: /Filtros avanzados/i,
  }))

  await waitFor(() => {
    expect(screen.getByRole('option', {
      name: /Pamplona/,
    })).toBeInTheDocument()
  })

  return onApply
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

  it('habilita los filtros de estado', async () => {
    await openFilters()

    for (const label of [
      'Estado del viaje',
      'Estado de compra',
    ]) {
      expect(screen.getByLabelText(label)).toBeEnabled()
    }

    expect(screen.getByLabelText('Agrupar por')).toBeEnabled()
  })

  it('permite limpiar la agrupacion', async () => {
    await openFilters()

    const group = screen.getByLabelText('Agrupar por')

    fireEvent.change(group, {
      target: { value: 'mes' },
    })

    fireEvent.click(screen.getByRole('button', {
      name: /Limpiar filtros/i,
    }))

    expect(group).toHaveValue('dia')
  })

  it('permite cambiar la agrupacion', async () => {
    await openFilters()

    const group = screen.getByLabelText('Agrupar por')

    fireEvent.change(group, { target: { value: 'mes' } })

    expect(group).toHaveValue('mes')
  })

  it('aplica la agrupacion seleccionada', async () => {
    const onApply = await openFilters()

    fireEvent.change(screen.getByLabelText('Agrupar por'), {
      target: { value: 'semana' },
    })

    fireEvent.click(screen.getByRole('button', {
      name: /Aplicar filtros/i,
    }))

    expect(onApply).toHaveBeenCalledWith(
      expect.objectContaining({ agrupacion: 'semana' })
    )
  })

  it('deshabilita aplicar mientras se cargan indicadores', () => {
    render(
      <IndicadoresFiltros
        token={token}
        onApply={vi.fn()}
        busy
      />
    )

    fireEvent.click(screen.getByRole('button', {
      name: /Filtros avanzados/i,
    }))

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



it('aplica los filtros de ruta bus y conductor', async () => {
  const onApply = await openFilters()

  for (const label of ['Ruta', 'Bus', 'Conductor']) {
    const select = screen.getByLabelText(label)
    expect(select).toBeEnabled()
    fireEvent.change(select, { target: { value: '1' } })
  }

  fireEvent.click(screen.getByRole('button', {
    name: /Aplicar filtros/i,
  }))

  expect(onApply).toHaveBeenCalledWith(
    expect.objectContaining({
      id_ruta: '1',
      id_bus: '1',
      id_conductor: '1',
    })
  )

  fireEvent.click(screen.getByRole('button', {
    name: /Limpiar filtros/i,
  }))

  expect(onApply).toHaveBeenLastCalledWith(
    expect.objectContaining({
      id_ruta: '',
      id_bus: '',
      id_conductor: '',
      agrupacion: 'dia',
    })
  )
})



it('aplica los estados de viaje y compra', async () => {
  const onApply = await openFilters()

  fireEvent.change(screen.getByLabelText('Estado del viaje'), {
    target: { value: 'FINALIZADO' },
  })

  fireEvent.change(screen.getByLabelText('Estado de compra'), {
    target: { value: 'PAGADA' },
  })

  fireEvent.click(screen.getByRole('button', {
    name: /Aplicar filtros/i,
  }))

  expect(onApply).toHaveBeenCalledWith(
    expect.objectContaining({
      estado_viaje: 'FINALIZADO',
      estado_compra: 'PAGADA',
    })
  )
})
