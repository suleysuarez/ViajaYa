// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { afterEach } from 'vitest'
import { cleanup } from '@testing-library/react'

import { describe, expect, it } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { IndicadoresViajes } from './IndicadoresViajes'

const trips = Array.from({ length: 12 }, (_, i) => ({
  id_viaje: i + 1,
  ocupadas: i + 1,
  capacidad: 40,
}))

describe('A1 - Detalle de viajes', () => {
  it('muestra un estado vacio cuando no hay viajes', () => {
    render(<IndicadoresViajes data={[]} />)

    expect(screen.getByText(/No hay viajes/i))
      .toBeInTheDocument()
  })

  it('muestra cinco registros por pagina', () => {
    const { container } = render(
      <IndicadoresViajes data={trips} />
    )

    expect(container.querySelectorAll('tbody tr'))
      .toHaveLength(5)
  })

  it('ordena los viajes por asientos ocupados', () => {
    const { container } = render(
      <IndicadoresViajes data={trips} />
    )

    expect(container.querySelector('tbody tr'))
      .toHaveTextContent('#12')
  })

  it('permite avanzar a la siguiente pagina', () => {
    render(<IndicadoresViajes data={trips} />)

    fireEvent.click(screen.getByText('Ver detalle por viaje'))

    fireEvent.click(screen.getByRole('button', {
      name: 'Siguiente',
    }))

    expect(screen.getByText(/2 de 3/))
      .toBeInTheDocument()
  })

  it('deshabilita el boton anterior en la primera pagina', () => {
    render(<IndicadoresViajes data={trips} />)

    fireEvent.click(screen.getByText('Ver detalle por viaje'))

    expect(screen.getByRole('button', {
      name: 'Anterior',
    })).toBeDisabled()
  })

  it('deshabilita el boton siguiente en la ultima pagina', () => {
    render(<IndicadoresViajes data={trips} />)

    fireEvent.click(screen.getByText('Ver detalle por viaje'))

    const next = screen.getByRole('button', {
      name: 'Siguiente',
    })

    fireEvent.click(next)
    fireEvent.click(next)

    expect(next).toBeDisabled()

    expect(screen.getByText(/3 de 3/))
      .toBeInTheDocument()
  })
})


afterEach(cleanup)
