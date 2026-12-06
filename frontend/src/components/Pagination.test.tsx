// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Pagination } from './Pagination'
import { accessibilityViolations, describeViolations } from '../test-utils/axe'

afterEach(cleanup)

describe('Pagination', () => {
  it('marca la página actual y desactiva «anterior» en la primera', () => {
    render(<Pagination page={1} pages={5} onChange={vi.fn()} />)

    expect(screen.getByRole('navigation', { name: 'Paginación' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Página 1' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('button', { name: 'Página 2' })).not.toHaveAttribute('aria-current')
    expect(screen.getByRole('button', { name: 'Página anterior' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Página siguiente' })).toBeEnabled()
  })

  it('desactiva «siguiente» en la última página', () => {
    render(<Pagination page={5} pages={5} onChange={vi.fn()} />)
    expect(screen.getByRole('button', { name: 'Página siguiente' })).toBeDisabled()
  })

  it('cambia de página con los números y con las flechas', () => {
    const onChange = vi.fn()
    render(<Pagination page={3} pages={5} onChange={onChange} />)

    fireEvent.click(screen.getByRole('button', { name: 'Página 5' }))
    fireEvent.click(screen.getByRole('button', { name: 'Página anterior' }))
    fireEvent.click(screen.getByRole('button', { name: 'Página siguiente' }))

    expect(onChange.mock.calls.map((c) => c[0])).toEqual([5, 2, 4])
  })

  it('no vuelve a avisar al pulsar la página actual', () => {
    const onChange = vi.fn()
    render(<Pagination page={2} pages={4} onChange={onChange} />)
    fireEvent.click(screen.getByRole('button', { name: 'Página 2' }))
    expect(onChange).not.toHaveBeenCalled()
  })

  it('resume con puntos suspensivos cuando hay muchas páginas', () => {
    render(<Pagination page={6} pages={12} onChange={vi.fn()} label="Rutas" />)
    const nav = screen.getByRole('navigation', { name: 'Rutas' })
    expect(nav.querySelectorAll('.pager__dots')).toHaveLength(2)
    expect(screen.getByRole('button', { name: 'Página 12' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Página 3' })).not.toBeInTheDocument()
  })

  it('no tiene violaciones de accesibilidad', async () => {
    const { container } = render(<Pagination page={4} pages={9} onChange={vi.fn()} />)
    const found = await accessibilityViolations(container)
    expect(found, describeViolations(found)).toEqual([])
  })
})