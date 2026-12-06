// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Destinos } from './Destinos'

vi.mock('../services/api', () => ({
  travelApi: {
    routes: vi.fn(async () => [
      { origen: 'Pamplona', destino: 'C\u00facuta', distancia_km: 75, duracion_estimada_min: 150 },
      { origen: 'C\u00facuta', destino: 'Oca\u00f1a', distancia_km: 195, duracion_estimada_min: 300 },
      { origen: 'Pamplona', destino: 'Chinacota ', distancia_km: 40, duracion_estimada_min: 60 },
      { origen: 'Pamplona', destino: 'mustiscua', distancia_km: 30, duracion_estimada_min: 45 },
      { origen: 'Bogot\u00e1', destino: 'Medell\u00edn', distancia_km: 420, duracion_estimada_min: 570 },
      { origen: 'Pamplona', destino: 'Bucaramanga', distancia_km: 125, duracion_estimada_min: 270 },
    ]),
  },
}))

afterEach(cleanup)

describe('Destinos regionales', () => {
  it('muestra solo rutas de Norte de Santander', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)

    expect(await screen.findByText('4 de 4 rutas')).toBeInTheDocument()
    expect(screen.queryByText('Medell\u00edn')).not.toBeInTheDocument()
    expect(screen.queryByText('Bucaramanga')).not.toBeInTheDocument()
    expect(screen.getByText('Mutiscua')).toBeInTheDocument()
    expect(screen.getByText('Chin\u00e1cota')).toBeInTheDocument()
  })

  it('permite alternar entre tarjetas y tabla', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('4 de 4 rutas')

    fireEvent.click(screen.getByRole('button', { name: /Tabla/ }))
    expect(screen.getByRole('table')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Tarjetas/ }))
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  })

  it('filtra ciudades sin depender de las tildes', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('4 de 4 rutas')

    fireEvent.change(screen.getByRole('searchbox'), {
      target: { value: 'chinacota' },
    })

    expect(screen.getByText('1 de 4 rutas')).toBeInTheDocument()
    expect(screen.getByText('Chin\u00e1cota')).toBeInTheDocument()
  })

  it('conserva la ruta original al buscar un viaje', async () => {
    const onSelectRoute = vi.fn()
    render(<Destinos onSelectRoute={onSelectRoute} />)
    await screen.findByText('4 de 4 rutas')

    fireEvent.click(screen.getAllByRole('button', { name: /Buscar viaje/ })[0])

    expect(onSelectRoute).toHaveBeenCalledWith('Pamplona', 'C\u00facuta')
  })
})
