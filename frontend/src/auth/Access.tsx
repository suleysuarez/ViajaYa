import { useEffect, useState, type ReactNode } from 'react'

import {
  ClerkProvider,
  SignIn,
  SignUp,
  UserButton,
  useAuth,
  useUser,
} from '@clerk/react'

import { esES } from '@clerk/localizations'
import type { Member } from '../types/travel'
import { Notice } from '../components/UI'
import { apiRequest, ApiError, type Token } from '../services/api'

import '../pages/auth-premium.css'

type AuthenticatedUser = {
  clerk_user_id: string
  rol: 'ADMINISTRADOR' | 'CLIENTE'
}

const key =
  import.meta.env.VITE_CLERK_PUBLISHABLE_KEY

export type Access = {
  member: Member | null
  configured: boolean
  token?: Token
  controls: ReactNode
}

type Render = (access: Access) => ReactNode

function verificationMessage(error: unknown): string {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 401:
        return 'Tu sesi\u00f3n no es v\u00e1lida o ha vencido. Cierra sesi\u00f3n e ingresa nuevamente.'
      case 403:
        return 'No tienes permisos para acceder a la plataforma.'
      case 429:
        return 'Demasiados intentos. Espera unos minutos antes de reintentar.'
    }
  }

  return 'No se pudo verificar la sesi\u00f3n con el servidor.'
}


/* =========================================
   VERIFICACION DE SESION CON EL BACKEND
   ========================================= */

function ClerkSession({
  render,
}: {
  render: Render
}) {
  const {
    isLoaded,
    isSignedIn,
    getToken,
    signOut,
    sessionId,
  } = useAuth()

  const { user } = useUser()

  const [verification, setVerification] =
    useState<{
      sessionId: string
      data: AuthenticatedUser | null
      error?: string
      conflict?: boolean
    } | null>(null)

  useEffect(() => {

    if (
      !isLoaded ||
      !isSignedIn ||
      !sessionId
    ) {
      setVerification(null)
      return
    }

    const controller =
      new AbortController()

    apiRequest<AuthenticatedUser>(
      '/acceso/me',
      () => getToken({ skipCache: true }),
    )
      .then((data) => {

        if (!controller.signal.aborted) {
          setVerification({
            sessionId,
            data,
          })
        }

      })
      .catch((error: unknown) => {

        if (!controller.signal.aborted) {
          setVerification({
            sessionId,
            data: null,
            conflict:
              error instanceof ApiError &&
              error.status === 409,
            error: verificationMessage(error),
          })
        }

      })

    return () => controller.abort()

  }, [
    isLoaded,
    isSignedIn,
    sessionId,
    getToken,
  ])

  /* =========================================
     VERIFICANDO SESION
     ========================================= */

  if (
    !isLoaded ||
    (
      isSignedIn &&
      (
        !user ||
        !verification ||
        verification.sessionId !== sessionId
      )
    )
  ) {
    return (
      <main
        className="wrap section"
        role="status"
      >
        Verificando sesión...
      </main>
    )
  }

  /* =========================================
     ERROR DE AUTENTICACION
     ========================================= */

  if (
    isSignedIn &&
    (
      verification?.error ||
      verification?.data?.clerk_user_id !== user?.id ||
      (
        verification?.data?.rol !== 'ADMINISTRADOR' &&
        verification?.data?.rol !== 'CLIENTE'
      )
    )
  ) {
    return (
      <main className="wrap section">

        {verification?.conflict ? (
          <div role="alert" className="stack">
            <h2>Conflicto con tu correo electr&oacute;nico</h2>

            <Notice>
              Este correo puede estar asociado a otra cuenta.
              Cierra sesi&oacute;n e intenta ingresar con tu cuenta original.
            </Notice>

            <p>
              Si no recuerdas tu contrase&ntilde;a,
              utiliza la opci&oacute;n de recuperaci&oacute;n de Clerk.
              Si el problema contin&uacute;a, contacta con el
              administrador de ViajaYa.
            </p>
          </div>
        ) : (
          <div role="alert">
            <Notice>
              {verification?.error ??
                'No se pudo verificar la sesi\u00f3n con el servidor.'}
            </Notice>
          </div>
        )}

        {verification?.conflict ? (
          <button
            type="button"
            onClick={() => void signOut({ redirectUrl: '/ingresar' })}
          >
            Cerrar sesi&oacute;n e ingresar con otra cuenta
          </button>
        ) : (
          <button
            onClick={() => window.location.reload()}
          >
            Reintentar
          </button>
        )}

        <UserButton />

      </main>
    )
  }

  /* =========================================
     VALIDACION DEL ROL DESDE EL BACKEND
     ========================================= */

  const member: Member | null =
    isSignedIn &&
    user &&
    verification?.data

      ? {
          name:
            user.fullName ||
            user.firstName ||
            'Viajero',

          email:
            user.primaryEmailAddress?.emailAddress,

          role:
            verification.data.rol === 'ADMINISTRADOR'
              ? 'admin'
              : 'cliente',
        }

      : null

  return render({
    member,
    configured: true,
    token: getToken,
    controls: member ? <UserButton /> : null,
  })
}

/* =========================================
   PROVEEDOR DE AUTENTICACION CLERK
   ========================================= */

export function AccessProvider({
  render,
}: {
  render: Render
}) {

  if (key) {

    return (
      <ClerkProvider
        publishableKey={key}
        localization={esES}

        appearance={{
          variables: {
            colorPrimary: '#e4002b',
            colorForeground: '#132e43',
            borderRadius: '0.85rem',

            fontFamily:
              'Manrope Variable, sans-serif',
          },
        }}

        signInFallbackRedirectUrl="/#sesion"
        signUpFallbackRedirectUrl="/#sesion"
      >

        <ClerkSession render={render} />

      </ClerkProvider>
    )
  }

  return render({
    member: null,
    configured: false,
    controls: null,
  })
}

/* =========================================
   VIAJAYA - AUTENTICACION CINEMATOGRAFICA
   ========================================= */

export function AuthPage({
  access,
  register,
}: {
  access: Access
  register: boolean
}) {

  return (
    <main className="auth-premium-page">

      {/* FONDO PANORAMICO HD */}

      <div
        className="auth-landscape"
        aria-hidden="true"
      />

      <div className="auth-premium-wrap">

        <div className="auth-premium-grid">

          {/* =====================================
              IDENTIDAD VISUAL IZQUIERDA
              ===================================== */}

          <section className="auth-brand">

            <p className="auth-premium-eyebrow">
              Transporte intermunicipal
            </p>

            {/* MARCA VIAJAYA */}

            <div
              className="auth-brand-logo"
              aria-label="ViajaYa"
            >
              Viaja<span>Ya</span>
            </div>

            {/* ESLOGAN */}

            <h1 className="auth-brand-title">
              Comienza una nueva

              <strong>
                aventura.
              </strong>
            </h1>

            <p className="auth-brand-description">
              Descubre Colombia, elige tu destino
              y disfruta cada kilómetro con ViajaYa.
            </p>

            <div
              className="auth-brand-line"
              aria-hidden="true"
            />

          </section>

          {/* =====================================
              FORMULARIO DE CRISTAL COMPACTO
              ===================================== */}

          <section
            className="auth-premium-panel"
            aria-label={
              register
                ? 'Crear cuenta'
                : 'Iniciar sesión'
            }
          >

            <div className="auth-premium-card">

              {access.configured ? (

                register ? (

                  /* REGISTRO REAL CON CLERK */

                  <SignUp
                    routing="path"
                    path="/registro"
                    signInUrl="/ingresar"
                  />

                ) : (

                  /* LOGIN REAL CON CLERK */

                  <SignIn
                    routing="path"
                    path="/ingresar"
                    signUpUrl="/registro"
                  />

                )

              ) : (

                /* CLERK SIN CONFIGURAR */

                <Notice>
                  El acceso con Clerk requiere
                  configurar VITE_CLERK_PUBLISHABLE_KEY.

                  La consulta pública sigue disponible.
                </Notice>

              )}

            </div>

          </section>

        </div>

      </div>

    </main>
  )
}