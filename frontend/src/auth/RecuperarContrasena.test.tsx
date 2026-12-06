/**
 * Módulo: RecuperarContrasena.test
 * Autor: [pendiente]
 * Descripción: Pruebas unitarias del flujo de recuperación de contraseña con Clerk.
 * Modificado por: Antigravity
 */
// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import '@testing-library/jest-dom/vitest'

const mocks = vi.hoisted(() => ({
  create: vi.fn(),
  sendCode: vi.fn(),
  verifyCode: vi.fn(),
  submitPassword: vi.fn(),
  finalize: vi.fn(),
  useSignIn: vi.fn(),
  useAuth: vi.fn(),
  useUser: vi.fn(),
}))

vi.mock('@clerk/react', () => ({
  ClerkProvider: ({ children }: { children: ReactNode }) => children,
  SignIn: () => <div>Formulario de inicio de sesión</div>,
  SignUp: () => <div>Formulario de registro</div>,
  UserButton: () => <button>Perfil de usuario</button>,
  useSignIn: mocks.useSignIn,
  useAuth: mocks.useAuth,
  useUser: mocks.useUser,
}))

import { RecuperarContrasena } from './RecuperarContrasena'
import { AuthPage } from './Access'

function buildSignInMock(status: string | null = null) {
  return {
    status,
    create: mocks.create,
    resetPasswordEmailCode: {
      sendCode: mocks.sendCode,
      verifyCode: mocks.verifyCode,
      submitPassword: mocks.submitPassword,
    },
    finalize: mocks.finalize,
  }
}

beforeEach(() => {
  vi.resetAllMocks()
  window.location.hash = ''

  mocks.create.mockResolvedValue({ error: null })
  mocks.sendCode.mockResolvedValue({ error: null })
  mocks.verifyCode.mockResolvedValue({ error: null })
  mocks.submitPassword.mockResolvedValue({ error: null })
  mocks.finalize.mockResolvedValue({ error: null })

  mocks.useSignIn.mockReturnValue({
    signIn: buildSignInMock(),
    fetchStatus: 'idle',
  })

  mocks.useAuth.mockReturnValue({
    isLoaded: true,
    isSignedIn: false,
    getToken: vi.fn(),
    signOut: vi.fn(),
    sessionId: null,
  })
  mocks.useUser.mockReturnValue({ user: null })
})

afterEach(() => {
  vi.useRealTimers()
  cleanup()
})

async function advanceToStep2(email = 'viajero@correo.com') {
  render(<RecuperarContrasena configured />)
  const emailInput = screen.getByLabelText('Correo electrónico')
  fireEvent.change(emailInput, { target: { value: email } })
  fireEvent.click(screen.getByRole('button', { name: 'Enviar código' }))
  await screen.findByLabelText(/D.gito 1 del c.digo/)
}

describe('RecuperarContrasena', () => {
  it('paso 1 envía el correo y avanza al paso 2', async () => {
    render(<RecuperarContrasena configured />)

    const emailInput = screen.getByLabelText('Correo electrónico')
    expect(emailInput).toHaveFocus()

    fireEvent.change(emailInput, { target: { value: '  viajero@correo.com  ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar código' }))

    await waitFor(() => {
      expect(mocks.create).toHaveBeenCalledWith({ identifier: 'viajero@correo.com' })
      expect(mocks.sendCode).toHaveBeenCalledTimes(1)
    })

    expect(await screen.findByLabelText(/D.gito 1 del c.digo/)).toHaveFocus()
    expect(screen.getByText(/Si el correo está registrado, te enviamos un código/)).toBeInTheDocument()
  })

  it('paso 2 valida la coincidencia de contraseñas antes de enviar', async () => {
    await advanceToStep2()

    fireEvent.change(screen.getByLabelText(/D.gito 1 del c.digo/), {
      target: { value: '123456' },
    })
    fireEvent.change(screen.getByLabelText('Nueva contraseña'), {
      target: { value: 'ClaveSeguraDe15Car' },
    })
    fireEvent.change(screen.getByLabelText('Confirmar contraseña'), {
      target: { value: 'OtraClaveDistinta15' },
    })

    fireEvent.click(screen.getByRole('button', { name: 'Cambiar contraseña' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Las contraseñas no coinciden.')
    expect(mocks.verifyCode).not.toHaveBeenCalled()
    expect(mocks.submitPassword).not.toHaveBeenCalled()
  })

  it('completa el flujo con éxito y redirige a la sesión', async () => {
    vi.useFakeTimers()
    render(<RecuperarContrasena configured />)

    fireEvent.change(screen.getByLabelText('Correo electrónico'), {
      target: { value: 'viajero@correo.com' },
    })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Enviar código' }))
    })

    fireEvent.change(screen.getByLabelText(/D.gito 1 del c.digo/), {
      target: { value: '654321' },
    })
    fireEvent.change(screen.getByLabelText('Nueva contraseña'), {
      target: { value: 'ClaveMuySegura2026!' },
    })
    fireEvent.change(screen.getByLabelText('Confirmar contraseña'), {
      target: { value: 'ClaveMuySegura2026!' },
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Cambiar contraseña' }))
    })

    expect(mocks.verifyCode).toHaveBeenCalledWith({ code: '654321' })
    expect(mocks.submitPassword).toHaveBeenCalledWith({ password: 'ClaveMuySegura2026!' })
    expect(mocks.finalize).toHaveBeenCalledTimes(1)
    expect(screen.getByText('Contraseña actualizada')).toBeInTheDocument()

    act(() => {
      vi.advanceTimersByTime(1000)
    })
    expect(window.location.hash).toBe('#sesion')
  })

  it('muestra error claro cuando el código es inválido sin perder lo escrito', async () => {
    mocks.verifyCode.mockResolvedValue({
      error: { code: 'form_code_incorrect', message: 'Incorrect code' },
    })

    await advanceToStep2()

    const codeInput = screen.getByLabelText(/D.gito 1 del c.digo/)
    const passInput = screen.getByLabelText('Nueva contraseña')
    const confirmInput = screen.getByLabelText('Confirmar contraseña')

    fireEvent.change(codeInput, { target: { value: '000000' } })
    fireEvent.change(passInput, { target: { value: 'ClaveMuySegura2026!' } })
    fireEvent.change(confirmInput, { target: { value: 'ClaveMuySegura2026!' } })

    fireEvent.click(screen.getByRole('button', { name: 'Cambiar contraseña' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(/El código es incorrecto/)
    const digits = screen.getAllByLabelText(/D.gito \d del c.digo/)
    expect(digits.map((d) => (d as HTMLInputElement).value).join('')).toBe('000000')
    expect(passInput).toHaveValue('ClaveMuySegura2026!')
    expect(mocks.submitPassword).not.toHaveBeenCalled()
  })

  it('muestra mensaje específico para cuenta sin contraseña (Google)', async () => {
    mocks.sendCode.mockResolvedValue({
      error: { code: 'strategy_for_user_invalid', message: 'Strategy not allowed' },
    })

    render(<RecuperarContrasena configured />)
    fireEvent.change(screen.getByLabelText('Correo electrónico'), {
      target: { value: 'google@correo.com' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar código' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(
      'Esta cuenta no usa contraseña. Entra con Google o con el código que te enviamos.',
    )
  })

  it('bloquea el botón ante HTTP 429 de Clerk', async () => {
    mocks.create.mockResolvedValue({
      error: { status: 429, code: 'too_many_requests', message: 'Too many requests' },
    })

    render(<RecuperarContrasena configured />)
    fireEvent.change(screen.getByLabelText('Correo electrónico'), {
      target: { value: 'viajero@correo.com' },
    })

    const submitButton = screen.getByRole('button', { name: 'Enviar código' })
    fireEvent.click(submitButton)

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Demasiados intentos. Espera un momento e inténtalo de nuevo')
    expect(submitButton).toBeDisabled()
  })

  it('no envía dos solicitudes al hacer doble clic rápido', async () => {
    let resolveCreate!: (value: { error: null }) => void
    mocks.create.mockImplementation(
      () => new Promise((resolve) => {
        resolveCreate = resolve
      }),
    )

    render(<RecuperarContrasena configured />)
    fireEvent.change(screen.getByLabelText('Correo electrónico'), {
      target: { value: 'viajero@correo.com' },
    })

    const submitButton = screen.getByRole('button', { name: 'Enviar código' })
    fireEvent.click(submitButton)
    fireEvent.click(submitButton)

    expect(mocks.create).toHaveBeenCalledTimes(1)
    expect(submitButton).toBeDisabled()

    await act(async () => {
      resolveCreate({ error: null })
    })
  })

  it('muestra el enlace "¿Olvidó su contraseña?" en la pantalla de inicio de sesión', () => {
    render(
      <AuthPage
        access={{ member: null, configured: true, controls: null }}
        register={false}
      />,
    )

    const link = screen.getByRole('link', { name: '¿Olvidó su contraseña?' })
    expect(link).toHaveAttribute('href', '/recuperar-contrasena')
  })
})
