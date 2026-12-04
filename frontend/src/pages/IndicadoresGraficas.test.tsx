// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { IndicadoresGraficas } from './IndicadoresGraficas'

afterEach(cleanup)

const metrics = {
  tendencia: [
    { periodo: '2026-12-01', ingresos: 50000 },
    { periodo: '2026-12-02', ingresos: 80000 },
  ],
  demandaHoraria: [
    { dia: 1, hora: 8, vendidos: 12 },
    { dia: 2, hora: 10, vendidos: 8 },
  ],
  reembolsos: [
    { tramo: '90%', cantidad: 3 },
    { tramo: '50%', cantidad: 2 },
    { tramo: '0%', cantidad: 1 },
  ],
  pagos: [
    { etapa: 'Registradas', cantidad: 20 },
    { etapa: 'Pagadas', cantidad: 15 },
  ],
}

describe('A1 - Graficas avanzadas', () => {
  it('muestra las cuatro graficas sin datos', () => {
    const { container } = render(<IndicadoresGraficas />)

    expect(container.querySelectorAll('.a1-chart'))
      .toHaveLength(4)

    expect(container.querySelectorAll('.a1-chart-empty'))
      .toHaveLength(4)
  })

  it('maneja conjuntos de datos vacios', () => {
    const { container } = render(
      <IndicadoresGraficas metrics={{
        tendencia: [],
        demandaHoraria: [],
        reembolsos: [],
        pagos: [],
      }} />
    )

    expect(container.querySelectorAll('.a1-chart-empty'))
      .toHaveLength(4)
  })

  it('renderiza la tendencia de ventas', () => {
    const { container } = render(
      <IndicadoresGraficas metrics={metrics} />
    )

    expect(container.querySelector('svg polyline'))
      .toBeInTheDocument()
  })

  it('muestra los datos de demanda horaria', () => {
    render(<IndicadoresGraficas metrics={metrics} />)

    expect(screen.getByText('08:00')).toBeInTheDocument()
    expect(screen.getByText('10:00')).toBeInTheDocument()
    expect(screen.getByText('12')).toBeInTheDocument()
  })

  it('muestra la distribucion de reembolsos', () => {
    const { container } = render(
      <IndicadoresGraficas metrics={metrics} />
    )

    expect(container.querySelector('.a1-donut'))
      .toHaveTextContent('6')

    expect(screen.getByText('90%')).toBeInTheDocument()
    expect(screen.getByText('50%')).toBeInTheDocument()
  })

  it('muestra las etapas del embudo de pagos', () => {
    render(<IndicadoresGraficas metrics={metrics} />)

    expect(screen.getByText('Registradas')).toBeInTheDocument()
    expect(screen.getByText('Pagadas')).toBeInTheDocument()
    expect(screen.getByText('20')).toBeInTheDocument()
    expect(screen.getByText('15')).toBeInTheDocument()
  })

  it('proporciona tablas de datos para las cuatro graficas', () => {
    const { container } = render(
      <IndicadoresGraficas metrics={metrics} />
    )

    expect(container.querySelectorAll('table'))
      .toHaveLength(4)
  })
})
