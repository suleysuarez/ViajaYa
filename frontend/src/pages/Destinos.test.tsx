// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Destinos } from './Destinos'
import { accessibilityViolations, describeViolations } from '../test-utils/axe'

vi.mock('../services/api', () => ({
  travelApi: {
    routes: vi.fn(async () => [
      { id_ruta: 1, origen: 'Pamplona', destino: 'C\u00facuta', distancia_km: 75, duracion_estimada_min: 150 },
      { id_ruta: 2, origen: 'C\u00facuta', destino: 'Oca\u00f1a', distancia_km: 195, duracion_estimada_min: 300 },
      { id_ruta: 3, origen: 'Pamplona', destino: 'Chinacota ', distancia_km: 40, duracion_estimada_min: 60 },
      { id_ruta: 4, origen: 'Pamplona', destino: 'mustiscua', distancia_km: 30, duracion_estimada_min: 45 },
      { id_ruta: 5, origen: 'Bogot\u00e1', destino: 'Medell\u00edn', distancia_km: 420, duracion_estimada_min: 570 },
      { id_ruta: 6, origen: 'Pamplona', destino: 'Bucaramanga', distancia_km: 125, duracion_estimada_min: 270 },
    ]),
  },
}))

afterEach(cleanup)

describe('Destinos regionales', () => {
  it('muestra solo rutas de Norte de Santander', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)

    expect(await screen.findByText('Mostrando 1 - 4 de 4 rutas')).toBeInTheDocument()
    expect(screen.queryByText('Medell\u00edn')).not.toBeInTheDocument()
    expect(screen.queryByText('Bucaramanga')).not.toBeInTheDocument()
    expect(screen.getByText('Mutiscua')).toBeInTheDocument()
    expect(screen.getByText('Chin\u00e1cota')).toBeInTheDocument()
  })

  it('permite alternar entre tarjetas y tabla', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 4 de 4 rutas')

    fireEvent.click(screen.getByRole('button', { name: /Tabla/ }))
    expect(screen.getByRole('table')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Tarjetas/ }))
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  })

  it('filtra ciudades sin depender de las tildes', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 4 de 4 rutas')

    fireEvent.change(screen.getByRole('searchbox'), {
      target: { value: 'chinacota' },
    })

    expect(screen.getByText('Mostrando 1 - 1 de 1 rutas')).toBeInTheDocument()
    expect(screen.getByText('Chin\u00e1cota')).toBeInTheDocument()
  })

  it('conserva la ruta original al buscar un viaje', async () => {
    const onSelectRoute = vi.fn()
    render(<Destinos onSelectRoute={onSelectRoute} />)
    await screen.findByText('Mostrando 1 - 4 de 4 rutas')

    fireEvent.click(screen.getAllByRole('button', { name: /Buscar viaje/ })[0])

    expect(onSelectRoute).toHaveBeenCalledWith('Pamplona', 'C\u00facuta')
  })
})

describe('Destinos: paginación', () => {
  const many = Array.from({ length: 25 }, (_, i) => ({
    id_ruta: i + 1,
    origen: 'Pamplona',
    destino: i % 2 ? 'Cúcuta' : 'Ocaña',
    distancia_km: 10 + i,
    duracion_estimada_min: 30 + i,
  }))

  const load = async (rows: unknown[]) => {
    const { travelApi } = await import('../services/api')
    vi.mocked(travelApi.routes).mockResolvedValueOnce(rows as never)
  }

  it('muestra 10 por página y avanza con la botonera', async () => {
    await load(many)
    render(<Destinos onSelectRoute={vi.fn()} />)

    expect(await screen.findByText('Mostrando 1 - 10 de 25 rutas')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /Buscar viaje/ })).toHaveLength(10)

    fireEvent.click(screen.getByRole('button', { name: 'Página 3' }))
    expect(screen.getByText('Mostrando 21 - 25 de 25 rutas')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /Buscar viaje/ })).toHaveLength(5)
    expect(screen.getByRole('button', { name: 'Página 3' })).toHaveAttribute('aria-current', 'page')
  })

  it('cambia la cantidad por página y vuelve a la primera', async () => {
    await load(many)
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 10 de 25 rutas')

    fireEvent.click(screen.getByRole('button', { name: 'Página 2' }))
    fireEvent.change(screen.getByRole('combobox'), { target: { value: '20' } })

    expect(screen.getByText('Mostrando 1 - 20 de 25 rutas')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Página 1' })).toHaveAttribute('aria-current', 'page')
  })

  it('al buscar regresa a la primera página', async () => {
    await load(many)
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 10 de 25 rutas')

    fireEvent.click(screen.getByRole('button', { name: 'Página 3' }))
    fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'ocana' } })

    expect(screen.getByText('Mostrando 1 - 10 de 13 rutas')).toBeInTheDocument()
  })

  it('la tabla usa «Ruta intermunicipal» y paginación también', async () => {
    await load(many)
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 10 de 25 rutas')

    fireEvent.click(screen.getByRole('button', { name: /Tabla/ }))
    expect(screen.getByRole('columnheader', { name: 'Ruta intermunicipal' })).toBeInTheDocument()
    expect(screen.getAllByRole('row')).toHaveLength(11)
  })

  it('no tiene violaciones de accesibilidad en tarjetas ni en tabla', async () => {
    await load(many)
    const { container } = render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 10 de 25 rutas')

    let found = await accessibilityViolations(container)
    expect(found, describeViolations(found)).toEqual([])

    fireEvent.click(screen.getByRole('button', { name: /Tabla/ }))
    found = await accessibilityViolations(container)
    expect(found, describeViolations(found)).toEqual([])
  })
})

describe('Destinos: encabezado y diseño', () => {
  it('el video del bus es decorativo, silenciado y se reproduce en bucle', async () => {
    const { container } = render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 4 de 4 rutas')

    const art = container.querySelector('.dest-art')
    expect(art).toHaveAttribute('aria-hidden', 'true')
    expect(art?.querySelectorAll('img, svg')).toHaveLength(0)
    const busVideo = art?.querySelector('video.dest-art__bus')
    expect(busVideo).toHaveProperty('autoplay', true)
    expect(busVideo).toHaveProperty('loop', true)
    expect(busVideo).toHaveProperty('muted', true)
    expect(busVideo).toHaveProperty('playsInline', true)
  })

  it('el botón de cada ruta dice de dónde a dónde va', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 4 de 4 rutas')

    expect(
      screen.getByRole('button', { name: 'Buscar viaje de Pamplona a Cúcuta' }),
    ).toBeInTheDocument()
  })

  it('sin datos de frecuencia no muestra la columna ni inventa salidas por día', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 4 de 4 rutas')

    expect(screen.queryByText(/salidas?\/día/i)).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Tabla/ }))
    expect(screen.queryByRole('columnheader', { name: 'Frecuencia' })).not.toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'Duración est.' })).toBeInTheDocument()
  })

  it('el pie de la tabla trae el resumen, la cantidad por página y la paginación', async () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    await screen.findByText('Mostrando 1 - 4 de 4 rutas')
    fireEvent.click(screen.getByRole('button', { name: /Tabla/ }))

    expect(screen.getByRole('combobox')).toHaveValue('10')
    expect(screen.getByRole('navigation', { name: 'Paginación de rutas' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Página 1' })).toHaveAttribute('aria-current', 'page')
  })
})