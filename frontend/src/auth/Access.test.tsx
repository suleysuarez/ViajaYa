/**
 * Módulo: Access.test
 * Autor: [pendiente]
 * Descripción: Pruebas unitarias de autenticación y configuración de Clerk.
 * Modificado por: Antigravity
 */
// @vitest-environment jsdom

import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import '@testing-library/jest-dom/vitest'

const mocks = vi.hoisted(() => ({
  useAuth: vi.fn(),
  useUser: vi.fn(),
  apiRequest: vi.fn(),
  getToken: vi.fn(),
  signOut: vi.fn(),
  clerkProviderProps: vi.fn(),
}))

vi.mock('@clerk/react', () => ({
  ClerkProvider: ({
    children,
    ...props
  }: {
    children: ReactNode
    appearance?: unknown
  }) => {
    mocks.clerkProviderProps(props)
    return children
  },
  SignIn: () => <div>Formulario de inicio de sesión</div>,
  SignUp: () => <div>Formulario de registro</div>,
  UserButton: () => <button>Perfil de usuario</button>,
  useAuth: mocks.useAuth,
  useUser: mocks.useUser,
}))

vi.mock('../services/api', async (importOriginal) => ({
  ...await importOriginal<typeof import('../services/api')>(),
  apiRequest: mocks.apiRequest,
}))

beforeEach(() => {
  vi.resetModules()
  vi.resetAllMocks()

  vi.stubEnv('VITE_CLERK_PUBLISHABLE_KEY', 'pk_test_simulated')

  mocks.getToken.mockResolvedValue('token-prueba')

  mocks.useAuth.mockReturnValue({
    isLoaded: true,
    isSignedIn: true,
    sessionId: 'session-test',
    signOut: mocks.signOut,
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
      await screen.findByText(/No pudimos verificar tu sesión/)
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: 'Reintentar conexión' })
    ).toBeInTheDocument()
  })

  it('rechaza una identidad que no coincide con Clerk', async () => {
    mocks.apiRequest.mockResolvedValue({
      clerk_user_id: 'otro-usuario',
      rol: 'ADMINISTRADOR',
    })

    await renderAccess()

    expect(
      await screen.findByRole('heading', { name: /Tu sesión necesita renovarse/ })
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
        await screen.findByText(/No pudimos verificar tu sesi.n/)
      ).toBeInTheDocument()

      expect(screen.queryByText('admin')).not.toBeInTheDocument()
      expect(screen.queryByText('cliente')).not.toBeInTheDocument()
    },
  )
})

describe('M4 - Conflicto de correo', () => {
  it('muestra un mensaje especifico ante HTTP 409', async () => {
    const { ApiError } = await import('../services/api')

    mocks.apiRequest.mockRejectedValue(
      new ApiError('Correo duplicado', 409)
    )

    await renderAccess()

    expect(
      await screen.findByRole('heading', {
        name: /No pudimos vincular tu cuenta/,
      })
    ).toBeInTheDocument()

    expect(screen.queryByText('admin')).not.toBeInTheDocument()
    expect(screen.queryByText('cliente')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', {
      name: 'Reintentar',
    })).not.toBeInTheDocument()
  })

  it('permite cerrar sesion para cambiar de cuenta', async () => {
    const { ApiError } = await import('../services/api')

    mocks.signOut.mockResolvedValue(undefined)
    mocks.apiRequest.mockRejectedValue(
      new ApiError('Correo duplicado', 409)
    )

    await renderAccess()

    const button = await screen.findByRole('button', {
      name: /Volver al inicio de sesi.n/,
    })

    fireEvent.click(button)

    expect(mocks.signOut).toHaveBeenCalledWith({
      redirectUrl: '/#ingresar',
    })
  })

  it('conserva el mensaje generico para errores distintos de 409', async () => {
    const { ApiError } = await import('../services/api')

    mocks.apiRequest.mockRejectedValue(
      new ApiError('Error del servidor', 500)
    )

    await renderAccess()

    expect(
      await screen.findByText(/No pudimos verificar tu sesi.n/)
    ).toBeInTheDocument()

    expect(screen.queryByText(
      /No pudimos vincular tu cuenta/
    )).not.toBeInTheDocument()
  })
})


describe('Estados de error de autenticacion', () => {
  it.each([
    [401, /ha expirado/],
    [403, /no tiene permisos/],
    [429, /demasiados intentos/],
  ] as const)(
    'presenta el mensaje correspondiente a HTTP %s',
    async (status, message) => {
      const { ApiError } = await import('../services/api')

      mocks.apiRequest.mockRejectedValue(
        new ApiError('Error de autenticacion', status)
      )

      await renderAccess()

      expect(await screen.findByText(message)).toBeInTheDocument()
      expect(screen.queryByText('admin')).not.toBeInTheDocument()
      expect(screen.queryByText('cliente')).not.toBeInTheDocument()
      expect(screen.getByRole('alert')).toBeInTheDocument()
    }
  )
})


describe('Session retry after rate limit', () => {
  it('allows a successful retry after HTTP 429', async () => {
    const { ApiError } = await import('../services/api')

    mocks.apiRequest
      .mockRejectedValueOnce(new ApiError('Rate limit', 429))
      .mockResolvedValueOnce({
        clerk_user_id: 'user-test',
        rol: 'ADMINISTRADOR',
      })

    await renderAccess()

    const retry = await screen.findByRole('button', {
      name: /Reintentar conexi.n/,
    })

    expect(retry).toBeEnabled()
    fireEvent.click(retry)

    expect(await screen.findByText('admin')).toBeInTheDocument()
    expect(mocks.apiRequest).toHaveBeenCalledTimes(2)
  })
})


describe('Session recovery regression', () => {
  it('returns home by signing out from the error screen', async () => {
    mocks.apiRequest.mockRejectedValue(new Error('Unavailable'))
    mocks.signOut.mockResolvedValue(undefined)

    await renderAccess()

    const link = await screen.findByRole('link', {
      name: /cerrar sesion e ir al inicio/,
    })

    fireEvent.click(link)

    expect(mocks.signOut).toHaveBeenCalledWith({
      redirectUrl: '/#inicio',
    })
  })
})

describe('Configuración visual y aviso de desarrollo de Clerk', () => {
  beforeEach(() => {
    mocks.useAuth.mockReturnValue({
      isLoaded: true,
      isSignedIn: false,
      getToken: mocks.getToken,
      sessionId: null,
    })
    mocks.useUser.mockReturnValue({ user: null })
  })

  it('desactiva el aviso de desarrollo por defecto con clave pk_test_', async () => {
    vi.stubEnv('VITE_CLERK_PUBLISHABLE_KEY', 'pk_test_simulated')
    await renderAccess()

    expect(mocks.clerkProviderProps).toHaveBeenCalledWith(
      expect.objectContaining({
        appearance: expect.objectContaining({
          layout: expect.objectContaining({
            unsafe_disableDevelopmentModeWarnings: true,
          }),
          variables: expect.objectContaining({
            colorPrimary: '#e4002b',
            colorForeground: '#0f2a47',
          }),
        }),
      }),
    )
  })

  it('respeta VITE_CLERK_OCULTAR_AVISO_DEV=false en desarrollo', async () => {
    vi.stubEnv('VITE_CLERK_PUBLISHABLE_KEY', 'pk_test_simulated')
    vi.stubEnv('VITE_CLERK_OCULTAR_AVISO_DEV', 'false')
    await renderAccess()

    expect(mocks.clerkProviderProps).toHaveBeenCalledWith(
      expect.objectContaining({
        appearance: expect.objectContaining({
          layout: expect.objectContaining({
            unsafe_disableDevelopmentModeWarnings: false,
          }),
        }),
      }),
    )
  })

  it('nunca oculta el aviso cuando la clave es de producción (pk_live_)', async () => {
    vi.stubEnv('VITE_CLERK_PUBLISHABLE_KEY', 'pk_live_production')
    vi.stubEnv('VITE_CLERK_OCULTAR_AVISO_DEV', 'true')
    await renderAccess()

    expect(mocks.clerkProviderProps).toHaveBeenCalledWith(
      expect.objectContaining({
        appearance: expect.objectContaining({
          layout: expect.objectContaining({
            unsafe_disableDevelopmentModeWarnings: false,
          }),
        }),
      }),
    )
  })

  it('renderiza SignIn y SignUp dentro de la tarjeta glass', async () => {
    const { AuthPage } = await import('./Access')
    const baseAccess = { member: null, configured: true, controls: null }

    const { rerender } = render(<AuthPage access={baseAccess} register={false} />)
    expect(screen.getByText('Formulario de inicio de sesión')).toBeInTheDocument()

    rerender(<AuthPage access={baseAccess} register />)
    expect(screen.getByText('Formulario de registro')).toBeInTheDocument()
  })
})
