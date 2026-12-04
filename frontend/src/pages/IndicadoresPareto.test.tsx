// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { IndicadoresPareto } from './IndicadoresPareto'

afterEach(cleanup)

const routes = [
  { origen: 'Cartagena', destino: 'Barranquilla', vendidos: 1 },
  { origen: 'Pamplona', destino: 'Cucuta', vendidos: 5 },
  { origen: 'Barranquilla', destino: 'Santa Marta', vendidos: 2 },
]

describe('A1 - Pareto de rutas', () => {
  it('muestra un estado vacio sin ventas', () => {
    render(<IndicadoresPareto data={[]} />)

    expect(screen.getByText(/No hay ventas/i))
      .toBeInTheDocument()
  })

  it('muestra las barras de las rutas disponibles', () => {
    const { container } = render(
      <IndicadoresPareto data={routes} />
    )

    expect(container.querySelectorAll('svg rect'))
      .toHaveLength(3)
  })

  it('ordena las rutas por cantidad de ventas', () => {
    const { container } = render(
      <IndicadoresPareto data={routes} />
    )

    expect(container.querySelector('tbody tr'))
      .toHaveTextContent('Pamplona')
  })

  it('limita el ranking a diez rutas', () => {
    const data = Array.from({ length: 15 }, (_, i) => ({
      origen: 'Origen ' + i,
      destino: 'Destino ' + i,
      vendidos: i + 1,
    }))

    const { container } = render(
      <IndicadoresPareto data={data} />
    )

    expect(container.querySelectorAll('tbody tr'))
      .toHaveLength(10)
  })

  it('no inventa porcentajes acumulados', () => {
    const { container } = render(
      <IndicadoresPareto data={routes} />
    )

    expect(container.querySelector('svg polyline')).toBeNull()
  })

  it('muestra la linea acumulada cuando recibe datos validos', () => {
    const data = [
      { ...routes[1], acumulado: 62.5 },
      { ...routes[2], acumulado: 87.5 },
      { ...routes[0], acumulado: 100 },
    ]

    const { container } = render(
      <IndicadoresPareto data={data} />
    )

    expect(container.querySelector('svg polyline'))
      .toBeInTheDocument()
  })

  it('rechaza porcentajes acumulados invalidos', () => {
    const data = routes.map(r => ({
      ...r,
      acumulado: 150,
    }))

    const { container } = render(
      <IndicadoresPareto data={data} />
    )

    expect(container.querySelector('svg polyline')).toBeNull()
  })
})
