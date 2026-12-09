// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { IndicadoresFiltros } from './IndicadoresFiltros'
import { apiRequest } from '../services/api'

vi.mock('../services/api', () => ({
  apiRequest: vi.fn(),
}))

const token = async () => 'test-token'

afterEach(cleanup)

beforeEach(() => {
  vi.resetAllMocks()
  vi.mocked(apiRequest).mockImplementation(async path => {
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

describe('A1 - Filtros del dashboard', () => {
  it('muestra los filtros en línea desde el inicio', async () => {
    render(<IndicadoresFiltros token={token} />)
    expect(screen.getByLabelText('Ruta')).toBeInTheDocument()
    expect(screen.getByLabelText('Estado del viaje')).toBeInTheDocument()
    await waitFor(() => expect(apiRequest).toHaveBeenCalledTimes(3))
  })

  it('carga los catálogos de rutas, buses y conductores', async () => {
    render(<IndicadoresFiltros token={token} />)
    expect(await screen.findByRole('option', { name: /Pamplona/ })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'ABC123' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Conductor de prueba' })).toBeInTheDocument()
    expect(apiRequest).toHaveBeenCalledTimes(3)
  })

  it('permite cambiar la agrupación', () => {
    render(<IndicadoresFiltros token={token} />)
    const group = screen.getByLabelText('Agrupar por')
    fireEvent.change(group, { target: { value: 'mes' } })
    expect(group).toHaveValue('mes')
  })

  it('aplica la agrupación seleccionada', () => {
    const onApply = vi.fn()
    render(<IndicadoresFiltros token={token} onApply={onApply} />)
    fireEvent.change(screen.getByLabelText('Agrupar por'), { target: { value: 'semana' } })
    fireEvent.click(screen.getByRole('button', { name: /Aplicar filtros/i }))
    expect(onApply).toHaveBeenCalledWith(expect.objectContaining({ agrupacion: 'semana' }))
  })

  it('aplica ruta, bus y conductor', async () => {
    const onApply = vi.fn()
    render(<IndicadoresFiltros token={token} onApply={onApply} />)
    await screen.findByRole('option', { name: /Pamplona/ })
    await screen.findByRole('option', { name: 'ABC123' })
    await screen.findByRole('option', { name: 'Conductor de prueba' })
    fireEvent.change(screen.getByLabelText('Ruta'), { target: { value: '1' } })
    fireEvent.change(screen.getByLabelText('Bus'), { target: { value: '1' } })
    fireEvent.change(screen.getByLabelText('Conductor'), { target: { value: '1' } })
    fireEvent.click(screen.getByRole('button', { name: /Aplicar filtros/i }))
    expect(onApply).toHaveBeenCalledWith(expect.objectContaining({
      id_ruta: '1',
      id_bus: '1',
      id_conductor: '1',
    }))
  })

  it('aplica los estados de viaje y compra', () => {
    const onApply = vi.fn()
    render(<IndicadoresFiltros token={token} onApply={onApply} />)
    fireEvent.change(screen.getByLabelText('Estado del viaje'), { target: { value: 'FINALIZADO' } })
    fireEvent.change(screen.getByLabelText('Estado de compra'), { target: { value: 'PAGADA' } })
    fireEvent.click(screen.getByRole('button', { name: /Aplicar filtros/i }))
    expect(onApply).toHaveBeenCalledWith(expect.objectContaining({
      estado_viaje: 'FINALIZADO',
      estado_compra: 'PAGADA',
    }))
  })

  it('limpia todos los filtros y aplica los valores iniciales', () => {
    const onApply = vi.fn()
    render(<IndicadoresFiltros token={token} onApply={onApply} />)
    fireEvent.change(screen.getByLabelText('Agrupar por'), { target: { value: 'mes' } })
    fireEvent.change(screen.getByLabelText('Estado del viaje'), { target: { value: 'FINALIZADO' } })
    fireEvent.click(screen.getByRole('button', { name: /Limpiar filtros/i }))
    expect(screen.getByLabelText('Agrupar por')).toHaveValue('dia')
    expect(screen.getByLabelText('Estado del viaje')).toHaveValue('')
    expect(onApply).toHaveBeenLastCalledWith({
      id_ruta: '',
      id_bus: '',
      id_conductor: '',
      estado_viaje: '',
      estado_compra: '',
      agrupacion: 'dia',
    })
  })

  it('deshabilita los controles mientras se actualizan los indicadores', () => {
    render(<IndicadoresFiltros token={token} onApply={vi.fn()} busy />)
    expect(screen.getByLabelText('Ruta')).toBeDisabled()
    expect(screen.getByLabelText('Agrupar por')).toBeDisabled()
    expect(screen.getByRole('button', { name: /Aplicar filtros/i })).toBeDisabled()
  })
})
