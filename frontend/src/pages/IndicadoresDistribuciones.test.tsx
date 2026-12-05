// @vitest-environment jsdom

import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen, within } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { IndicadoresDistribuciones } from './IndicadoresDistribuciones'
import type { AdminIndicators } from '../utils/adminIndicators'

afterEach(cleanup)

const metrics = {
  operacion: {
    ocupacion_por_ruta: [
      {
        id_ruta: 1,
        origen: 'Pamplona',
        destino: 'Cucuta',
        ocupacion_promedio: 85,
        muestra_insuficiente: false,
      },
      {
        id_ruta: 2,
        origen: 'Bogota',
        destino: 'Tunja',
        ocupacion_promedio: 40,
        muestra_insuficiente: true,
      },
    ],
  },
  estadisticas_ventas: {
    pasajeros_por_compra: [
      { pasajeros: 2, compras: 10 },
    ],
  },
  estadisticas_clientes: {
    distribucion_compras: [
      { compras: 3, clientes: 7 },
    ],
  },
  estadisticas_cancelaciones: {
    por_ruta: [
      {
        origen: 'Pamplona',
        destino: 'Bucaramanga',
        cantidad: 4,
      },
    ],
  },
} as unknown as AdminIndicators

describe('Distribuciones A1', () => {
  it('muestra la ocupacion por ruta', () => {
    render(<IndicadoresDistribuciones metrics={metrics} />)

    const table = screen.getByRole('table', {
      name: 'Ocupacion promedio por ruta',
    })

    expect(within(table).getByText('Pamplona - Cucuta')).toBeInTheDocument()
    expect(within(table).getByText('85 %')).toBeInTheDocument()
  })

  it('oculta rutas con muestra insuficiente', () => {
    render(<IndicadoresDistribuciones metrics={metrics} />)

    expect(screen.queryByText('Bogota - Tunja')).not.toBeInTheDocument()
  })

  it('muestra la distribucion de pasajeros', () => {
    render(<IndicadoresDistribuciones metrics={metrics} />)

    const table = screen.getByRole('table', {
      name: 'Pasajeros por compra',
    })

    expect(within(table).getByText('2 pasajero(s)')).toBeInTheDocument()
    expect(within(table).getByText('10')).toBeInTheDocument()
  })

  it('muestra la distribucion de clientes', () => {
    render(<IndicadoresDistribuciones metrics={metrics} />)

    const table = screen.getByRole('table', {
      name: 'Compras por cliente',
    })

    expect(within(table).getByText('3 compra(s)')).toBeInTheDocument()
    expect(within(table).getByText('7')).toBeInTheDocument()
  })

  it('muestra las cancelaciones por ruta', () => {
    render(<IndicadoresDistribuciones metrics={metrics} />)

    const table = screen.getByRole('table', {
      name: 'Cancelaciones por ruta',
    })

    expect(within(table).getByText('4')).toBeInTheDocument()
  })

  it('maneja indicadores sin datos', () => {
    render(
      <IndicadoresDistribuciones metrics={{} as AdminIndicators} />
    )

    expect(screen.getAllByText(/No hay datos/)).toHaveLength(4)
  })
})
