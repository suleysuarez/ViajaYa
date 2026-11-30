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
import type { Member, Role } from '../types/travel'
import { Notice } from '../components/UI'
import { apiRequest, type Token } from '../services/api'

import '../pages/auth-premium.css'

type AuthenticatedUser = {
  clerk_user_id: string
  rol: 'ADMINISTRADOR' | 'CLIENTE'
}

const demoEnabled =
  import.meta.env.VITE_DEMO_MODE === 'true'

const key =
  import.meta.env.VITE_CLERK_PUBLISHABLE_KEY
import { esES } from '@clerk/localizations'
import type { Member, Role } from '../types/travel'
import { Notice, Title } from '../components/UI'
import {apiRequest,type Token} from '../services/api'
const demoEnabled = import.meta.env.VITE_DEMO_MODE === 'true'
const key = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY

export type Access = {
  member: Member | null
  demo: boolean
  configured: boolean
  token?: Token
  controls: ReactNode
  enter?: (role: Role) => void
  exit?: () => void
}

type Render = (access: Access) => ReactNode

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
    sessionId,
  } = useAuth()

function ClerkSession({ render }: { render: Render }) {
  const { isLoaded, isSignedIn, getToken, userId } = useAuth()
  const { user } = useUser()

  const [verification, setVerification] =
    useState<{
      sessionId: string
      data: AuthenticatedUser | null
      error?: string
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
      .catch(() => {

        if (!controller.signal.aborted) {
          setVerification({
            sessionId,
            data: null,
            error:
              'No se pudo verificar la sesión con el servidor.',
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
      verification?.data?.clerk_user_id !== user?.id
    )
  ) {
    return (
      <main className="wrap section">

        <Notice>
          No se pudo verificar la sesión
          con el servidor.
        </Notice>

        <button
          onClick={() =>
            window.location.reload()
          }
        >
          Reintentar
        </button>

        <UserButton />

      <main className="wrap section" role="status">
        Verificando sesión...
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
    isSignedIn && user && verification?.data
      ? {
          name: user.fullName || user.firstName || 'Viajero',
          email: user.primaryEmailAddress?.emailAddress,
          role: verification.data.rol === 'ADMIN' ? 'admin' : 'cliente',
        }

      : null

  return render({
    member,
    demo: false,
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

  const [role, setRole] =
    useState<Role | null>(null)

  if (!demoEnabled && key) {

export function AccessProvider({ render }: { render: Render }) {
  const [role, setRole] = useState<Role | null>(null)

  if (!demoEnabled && key)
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

            colorPrimary: '#c40024',
            colorForeground: '#132e43',
            borderRadius: '0.6rem',
            fontFamily: 'Manrope Variable, sans-serif',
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

    member: role

      ? {
          name:
            role === 'admin'
              ? 'Administración demo'
              : 'Viajero demo',

          name: role === 'admin'
            ? 'Administración demo'
            : 'Viajero demo',
          role,
        }

      : null,

    demo: demoEnabled,

    configured: false,

    controls: null,

    enter:
      demoEnabled
        ? setRole
        : undefined,

    exit: () => setRole(null),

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
      {access.demo ? (
        <div className="card stack">
          <Notice>
            Entorno de demostración. Usa perfiles ficticios para recorrer la
            plataforma.
          </Notice>

          {(['cliente', 'admin'] as const).map((role) => (
            <button
              key={role}
              onClick={() => {
                access.enter?.(role)
                location.hash = role === 'admin' ? 'admin' : 'cuenta'
              }}
            >
              Viaja<span>Ya</span>
            </div>

            {/* ESLOGAN */}

            <h2 className="auth-brand-title">
              Comienza una nueva

              <strong>
                aventura.
              </strong>
            </h2>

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

              {/* MODO DEMOSTRACION */}

              {access.demo ? (

                <div className="stack">

                  <Notice>
                    Entorno de demostración.
                    Usa perfiles ficticios para
                    recorrer la plataforma.
                  </Notice>

                  {(
                    ['cliente', 'admin'] as const
                  ).map((role) => (

                    <button
                      key={role}
                      type="button"
                      onClick={() => {

                        access.enter?.(role)

                        location.hash =
                          role === 'admin'
                            ? 'admin'
                            : 'cuenta'
                      }}
                    >

                      Entrar como{' '}

                      {role === 'admin'
                        ? 'administrador'
                        : 'cliente'}{' '}

                      de prueba

                    </button>

                  ))}

                </div>

              ) : access.configured ? (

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

      ) : access.configured ? (
        register ? (
          <SignUp
            routing="path"
            path="/registro"
            signInUrl="/ingresar"
          />
        ) : (
          <SignIn
            routing="path"
            path="/ingresar"
            signUpUrl="/registro"
          />
        )
      ) : (
        <Notice>
          El acceso con Clerk requiere configurar VITE_CLERK_PUBLISHABLE_KEY. La
          consulta pública sigue disponible.
        </Notice>
      )}
    </main>
  )
}