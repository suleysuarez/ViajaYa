// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { afterEach } from 'vitest'
import { cleanup } from '@testing-library/react'

import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { IndicadoresAlertas } from './IndicadoresAlertas'

describe('A1 - Alertas de calidad', () => {
  it('muestra las seis reglas de calidad', () => {
    render(<IndicadoresAlertas />)

    for (const id of ['D1', 'D2', 'D3', 'D4', 'D5', 'D6']) {
      expect(screen.getAllByText(
        new RegExp('\\b' + id + '\\b')
      ).length).toBeGreaterThan(0)
    }
  })

  it('renderiza las alertas sin datos del backend', () => {
    const { container } = render(<IndicadoresAlertas />)

    expect(
      container.querySelectorAll('.a1-alert-row')
    ).toHaveLength(6)
  })

  it('acepta resultados sin inconsistencias', () => {
    const { container } = render(
      <IndicadoresAlertas metrics={{
        D1: 0, D2: 0, D3: 0,
        D4: 0, D5: 0, D6: 0,
      }} />
    )

    expect(
      container.querySelectorAll('.a1-alert-row')
    ).toHaveLength(6)
  })

  it('acepta resultados con inconsistencias', () => {
    const { container } = render(
      <IndicadoresAlertas metrics={{
        D1: 2, D2: 1, D3: 0,
        D4: 3, D5: 0, D6: 1,
      }} />
    )

    expect(
      container.querySelectorAll('.a1-alert-row')
    ).toHaveLength(6)
  })
})


afterEach(cleanup)
