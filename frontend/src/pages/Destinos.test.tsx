// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Destinos } from './Destinos'

afterEach(cleanup)

describe('Destinos: explorador de rutas', () => {
  it('muestra las 20 conexiones configuradas', () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    expect(screen.getByText('20 de 20 rutas')).toBeInTheDocument()
    expect(screen.getAllByText('Pamplona').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Cúcuta').length).toBeGreaterThan(0)
  })

  it('permite alternar entre tarjetas y tabla', () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    fireEvent.click(screen.getByRole('button', { name: /Tabla/ }))
    expect(screen.getByRole('table')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Tarjetas/ }))
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  })

  it('filtra rutas por ciudad', () => {
    render(<Destinos onSelectRoute={vi.fn()} />)
    fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Cartagena' } })
    expect(screen.getByText('2 de 20 rutas')).toBeInTheDocument()
    expect(screen.getByText('Barranquilla')).toBeInTheDocument()
    expect(screen.queryByText('Villavicencio')).not.toBeInTheDocument()
  })

  it('devuelve origen y destino al seleccionar una ruta', () => {
    const onSelectRoute = vi.fn()
    render(<Destinos onSelectRoute={onSelectRoute} />)
    fireEvent.click(screen.getAllByRole('button', { name: /Buscar viaje/ })[0])
    expect(onSelectRoute).toHaveBeenCalledWith('Pamplona', 'Cúcuta')
  })
})
