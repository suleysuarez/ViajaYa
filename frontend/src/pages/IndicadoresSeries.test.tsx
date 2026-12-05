// @vitest-environment jsdom

import { afterEach, describe, expect, it } from 'vitest'
import {
  cleanup, render, screen, fireEvent, within,
} from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { IndicadoresSeries } from './IndicadoresSeries'
import type { AdminIndicators } from '../utils/adminIndicators'

afterEach(cleanup)

const metrics = {
  desglose_temporal: [
    {
      periodo: '2026-11-01',
      viajes_programados: 40,
      conversion_compras: '66.67',
      ocupacion_porcentaje: null,
    },
    {
      periodo: '2026-12-01',
      viajes_programados: 242,
      conversion_compras: '40.00',
      ocupacion_porcentaje: '0.08',
    },
  ],
  serie_asistente: [
    {
      periodo: '2026-12-01',
      solicitudes: 10,
      consultas: 8,
      rechazadas: 2,
      usuarios_unicos: 3,
      tasa_limite: '20.00',
    },
  ],
} as unknown as AdminIndicators

function seleccionar(value: string) {
  fireEvent.change(screen.getByRole('combobox'), {
    target: { value },
  })
}

describe('Series temporales A1', () => {
  it('ofrece los doce indicadores', () => {
    render(<IndicadoresSeries metrics={metrics} />)

    expect(screen.getAllByRole('option')).toHaveLength(12)
  })

  it('muestra los viajes por defecto', () => {
    render(<IndicadoresSeries metrics={metrics} />)

    const table = screen.getByRole('table', {
      name: 'O1 - Viajes programados',
    })

    expect(within(table).getByText('242')).toBeInTheDocument()
  })

  it('permite cambiar el indicador', () => {
    render(<IndicadoresSeries metrics={metrics} />)

    seleccionar('conversion_compras')

    expect(screen.getByRole('img', {
      name: 'V2 - Conversion de compras',
    })).toBeInTheDocument()
  })

  it('conserva valores nulos', () => {
    render(<IndicadoresSeries metrics={metrics} />)

    seleccionar('ocupacion_porcentaje')

    expect(screen.getByText('No disponible')).toBeInTheDocument()
  })

  it('utiliza la serie independiente del asistente', () => {
    render(<IndicadoresSeries metrics={metrics} />)

    seleccionar('consultas')

    const table = screen.getByRole('table', {
      name: 'S1 - Consultas del asistente',
    })

    expect(within(table).getByText('8')).toBeInTheDocument()
    expect(within(table).queryByText('2026-11-01'))
      .not.toBeInTheDocument()
  })

  it('muestra la tasa de limite alcanzado', () => {
    render(<IndicadoresSeries metrics={metrics} />)

    seleccionar('tasa_limite')

    const table = screen.getByRole('table', {
      name: 'S3 - Tasa de limite alcanzado',
    })

    expect(within(table).getByText('20 %')).toBeInTheDocument()
  })

  it('maneja series vacias sin inventar datos', () => {
    render(
      <IndicadoresSeries metrics={{} as AdminIndicators} />
    )

    expect(screen.getByText(/No hay datos disponibles/))
      .toBeInTheDocument()
  })
})
