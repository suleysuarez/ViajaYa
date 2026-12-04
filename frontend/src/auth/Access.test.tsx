// @vitest-environment jsdom

import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import '@testing-library/jest-dom/vitest'

const mocks = vi.hoisted(() => ({
  useAuth: vi.fn(),
  useUser: vi.fn(),
  apiRequest: vi.fn(),
  getToken: vi.fn(),
}))

vi.mock('@clerk/react', () => ({
  ClerkProvider: ({ children }: { children: ReactNode }) => children,
  SignIn: () => <div>Formulario de inicio de sesión</div>,
  SignUp: () => <div>Formulario de registro</div>,
  UserButton: () => <button>Perfil de usuario</button>,
  useAuth: mocks.useAuth,
  useUser: mocks.useUser,
}))

vi.mock('../services/api', () => ({
  apiRequest: mocks.apiRequest,
}))

beforeEach(() => {
  vi.resetModules()
  vi.resetAllMocks()

  vi.stubEnv('VITE_DEMO_MODE', 'false')
  vi.stubEnv('VITE_CLERK_PUBLISHABLE_KEY', 'pk_test_simulated')

  mocks.getToken.mockResolvedValue('token-prueba')

  mocks.useAuth.mockReturnValue({
    isLoaded: true,
    isSignedIn: true,
    sessionId: 'session-test',
    getToken: mocks.getToken,
  })

  mocks.useUser.mockReturnValue({
    user: {
      id: 'user-test',
      fullName: 'Usuario de prueba',
      primaryEmailAddress: {
        emailAddress: 'prueba@example.com',
      },
    },
  })
})

afterEach(() => {
  cleanup()
  vi.unstubAllEnvs()
})

async function renderAccess() {
  const { AccessProvider } = await import('./Access')

  return render(
    <AccessProvider
      render={(access) => (
        <div>{access.member?.role || 'Sin sesión'}</div>
      )}
    />
  )
}

describe('Autenticación ViajaYa', () => {
  it('permite consultar la plataforma sin sesión', async () => {
    mocks.useAuth.mockReturnValue({
      isLoaded: true,
      isSignedIn: false,
      getToken: mocks.getToken,
      sessionId: null,
    })

    mocks.useUser.mockReturnValue({ user: null })

    await renderAccess()

    expect(screen.getByText('Sin sesión')).toBeInTheDocument()
    expect(mocks.apiRequest).not.toHaveBeenCalled()
  })

  it('verifica el rol administrador con el backend', async () => {
    mocks.apiRequest.mockResolvedValue({
      clerk_user_id: 'user-test',
      rol: 'ADMINISTRADOR',
    })

    await renderAccess()

    expect(await screen.findByText('admin')).toBeInTheDocument()

    expect(mocks.apiRequest).toHaveBeenCalledWith(
      '/acceso/me',
      expect.any(Function)
    )
  })

  it('verifica el rol cliente con el backend', async () => {
    mocks.apiRequest.mockResolvedValue({
      clerk_user_id: 'user-test',
      rol: 'CLIENTE',
    })

    await renderAccess()

    expect(await screen.findByText('cliente')).toBeInTheDocument()
  })

  it('maneja errores de conexión con el backend', async () => {
    mocks.apiRequest.mockRejectedValue(
      new Error('Servidor no disponible')
    )

    await renderAccess()

    expect(
      await screen.findByText(/No se pudo verificar la sesión/)
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: 'Reintentar' })
    ).toBeInTheDocument()
  })

  it('rechaza una identidad que no coincide con Clerk', async () => {
    mocks.apiRequest.mockResolvedValue({
      clerk_user_id: 'otro-usuario',
      rol: 'ADMINISTRADOR',
    })

    await renderAccess()

    expect(
      await screen.findByText(/No se pudo verificar la sesión/)
    ).toBeInTheDocument()

    expect(screen.queryByText('admin')).not.toBeInTheDocument()
  })
})

describe('Validacion de roles B1', () => {
  it.each(['ADMIN', 'INVITADO', '', null])(
    'rechaza un rol no reconocido: %s',
    async (rol) => {
      mocks.apiRequest.mockResolvedValue({
        clerk_user_id: 'user-test',
        rol,
      })

      await renderAccess()

      expect(
        await screen.findByText(/No se pudo verificar la sesi.n/)
      ).toBeInTheDocument()

      expect(screen.queryByText('admin')).not.toBeInTheDocument()
      expect(screen.queryByText('cliente')).not.toBeInTheDocument()
    },
  )
})
