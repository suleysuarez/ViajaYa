// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import App from './App'

const mocks = vi.hoisted(() => ({
  fail: false,
  role: null as 'admin' | 'cliente' | null,
  platform: false,
}))

vi.mock('./auth/Access', () => ({
  AccessProvider: ({ render }: {
    render: (access: import('./auth/Access').Access) => React.ReactNode
  }) => {
    if (mocks.fail) {
      throw new Error('Fallo del proveedor de autenticacion')
    }
    if (mocks.platform) {
      return render({
        member: mocks.role ? {
          name: 'Usuario de prueba',
          role: mocks.role,
        } : null,
        configured: true,
        token: async () => 'token-prueba',
        controls: null,
      })
    }
    return <div>Aplicacion disponible</div>
  },
  AuthPage: () => null,
}))

afterEach(() => {
  cleanup()
  mocks.fail = false
  mocks.platform = false
  mocks.role = null
  window.history.replaceState(null, '', '/')
  vi.restoreAllMocks()
})

describe('Integracion global de ErrorBoundary', () => {
  it('permite renderizar App normalmente', () => {
    render(<App />)

    expect(
      screen.getByText('Aplicacion disponible')
    ).toBeInTheDocument()
  })

  it('protege App ante un fallo del proveedor de autenticacion', () => {
    mocks.fail = true
    vi.spyOn(console, 'error').mockImplementation(() => {})

    render(<App />)

    expect(screen.getByRole('alert')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /Algo sali. mal/ })).toBeInTheDocument()

    expect(screen.getByRole('button', {
      name: /Recargar p.gina/,
    })).toBeInTheDocument()

    expect(screen.getByRole('button', {
      name: 'Volver al inicio',
    })).toBeInTheDocument()
  })
})


vi.mock('./pages/Home', () => ({
  Home: () => <div>Buscador publico</div>,
}))

vi.mock('./pages/Gestion', () => ({
  Gestion: () => <div>Panel administrativo autorizado</div>,
}))

vi.mock('./components/AdminNotifications', () => ({
  AdminNotifications: () => null,
}))

vi.mock('./components/Assistant', () => ({
  Assistant: () => null,
}))

vi.mock('./pages/MisCompras', () => ({
  MisCompras: () => <div>Compras del cliente</div>,
}))

vi.mock('./pages/Perfil', () => ({
  Perfil: () => <div>Perfil del cliente</div>,
}))

describe('Integracion de rutas y roles', () => {
  it('permite al visitante consultar la pagina publica', () => {
    mocks.platform = true
    render(<App />)
    expect(screen.getByText('Buscador publico')).toBeInTheDocument()
  })

  it('bloquea el panel administrativo al visitante', () => {
    mocks.platform = true
    window.history.replaceState(null, '', '/#admin')
    render(<App />)
    expect(screen.getByRole('heading', {
      name: /Inicia sesi.n para continuar/,
    })).toBeInTheDocument()
  })

  it('impide que un cliente acceda a administracion', () => {
    mocks.platform = true
    mocks.role = 'cliente'
    window.history.replaceState(null, '', '/#admin')
    render(<App />)
    expect(screen.getByText(
      /Acceso exclusivo de administraci.n/
    )).toBeInTheDocument()
  })

  it('permite al administrador acceder a su panel', async () => {
    mocks.platform = true
    mocks.role = 'admin'
    window.history.replaceState(null, '', '/#admin')
    render(<App />)
    expect(await screen.findByText(
      'Panel administrativo autorizado'
    )).toBeInTheDocument()
  })

  it('permite al cliente consultar sus compras', async () => {
    mocks.platform = true
    mocks.role = 'cliente'
    window.history.replaceState(null, '', '/#cuenta')
    render(<App />)
    expect(await screen.findByText(
      'Compras del cliente'
    )).toBeInTheDocument()
  })

  it('permite al cliente consultar su perfil', async () => {
    mocks.platform = true
    mocks.role = 'cliente'
    window.history.replaceState(null, '', '/#perfil')
    render(<App />)
    expect(await screen.findByText(
      'Perfil del cliente'
    )).toBeInTheDocument()
  })
})
