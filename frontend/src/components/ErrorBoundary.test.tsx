// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { ErrorBoundary } from './ErrorBoundary'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function BrokenComponent(): never {
  throw new Error('Error controlado de prueba')
}

describe('ErrorBoundary', () => {
  it('renderiza correctamente cuando no hay errores', () => {
    render(
      <ErrorBoundary>
        <p>ViajaYa funciona correctamente</p>
      </ErrorBoundary>
    )

    expect(
      screen.getByText('ViajaYa funciona correctamente')
    ).toBeInTheDocument()
  })

  it('captura errores de renderizado', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})

    render(
      <ErrorBoundary>
        <BrokenComponent />
      </ErrorBoundary>
    )

    expect(screen.getByRole('alert')).toBeInTheDocument()
    expect(screen.getByText('Algo salió mal')).toBeInTheDocument()
  })

  it('muestra las opciones de recuperación', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})

    render(
      <ErrorBoundary>
        <BrokenComponent />
      </ErrorBoundary>
    )

    expect(
      screen.getByRole('button', { name: 'Recargar página' })
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: 'Volver al inicio' })
    ).toBeInTheDocument()
  })
})


describe('Acciones de recuperacion', () => {
  it('ejecuta la accion de recargar', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const reload = vi.fn()

    render(
      <ErrorBoundary onReload={reload}>
        <BrokenComponent />
      </ErrorBoundary>
    )

    fireEvent.click(screen.getByRole('button', {
      name: /Recargar p.gina/,
    }))

    expect(reload).toHaveBeenCalledTimes(1)
  })

  it('ejecuta la accion de volver al inicio', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const home = vi.fn()

    render(
      <ErrorBoundary onHome={home}>
        <BrokenComponent />
      </ErrorBoundary>
    )

    fireEvent.click(screen.getByRole('button', {
      name: 'Volver al inicio',
    }))

    expect(home).toHaveBeenCalledTimes(1)
  })
})
