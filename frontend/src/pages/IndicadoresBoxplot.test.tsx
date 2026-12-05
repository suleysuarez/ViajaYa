// @vitest-environment jsdom

import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { IndicadoresBoxplot } from './IndicadoresBoxplot'
import type { DescriptiveStatistics } from '../utils/adminIndicators'

afterEach(cleanup)

const stats: DescriptiveStatistics = {
  n: 10,
  media: 50,
  mediana: 50,
  desviacion_estandar: 20,
  minimo: 10,
  maximo: 90,
  p25: 30,
  p75: 70,
  p90: 85,
  muestra_insuficiente: false,
  histograma: [],
}

describe('Diagramas de caja A1', () => {
  it('renderiza los cinco valores estadisticos', () => {
    render(
      <IndicadoresBoxplot stats={stats} title="Ocupacion" />
    )

    expect(screen.getByRole('img')).toHaveAccessibleName(
      /minimo 10, Q1 30, mediana 50, Q3 70, maximo 90/
    )
  })

  it('oculta la grafica cuando la muestra es insuficiente', () => {
    render(
      <IndicadoresBoxplot
        stats={{ ...stats, n: 4, muestra_insuficiente: true }}
        title="Ocupacion"
      />
    )

    expect(screen.getByText(/Muestra insuficiente/)).toBeInTheDocument()
    expect(screen.queryByRole('img')).not.toBeInTheDocument()
  })

  it('maneja valores iguales sin dividir por cero', () => {
    render(
      <IndicadoresBoxplot
        stats={{
          ...stats,
          minimo: 50,
          p25: 50,
          mediana: 50,
          p75: 50,
          maximo: 50,
        }}
        title="Ocupacion"
      />
    )

    expect(screen.getByRole('img').outerHTML).not.toMatch(/NaN|Infinity/)
  })
})
