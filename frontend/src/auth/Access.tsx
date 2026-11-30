import { useEffect, useState, type ReactNode } from 'react'

import {
  ClerkProvider,
  SignIn,
  SignUp,
  UserButton,
  useAuth,
  useUser,
} from '@clerk/react'

import {
  BusFront,
  Ticket,
  ShieldCheck,
  MapPin,
} from 'lucide-react'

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

  /* VERIFICANDO SESION */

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

  /* ERROR DE AUTENTICACION */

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

      </main>

    )
  }

  /* VALIDACION DEL ROL DESDE EL BACKEND */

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

    member: role

      ? {
          name:
            role === 'admin'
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
   PAGINA DE REGISTRO E INICIO DE SESION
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

      <div className="auth-premium-wrap">

        <div className="auth-premium-grid">

          {/* =====================================
              PRESENTACION VISUAL IZQUIERDA
              ===================================== */}

          <section className="auth-premium-visual">

            <div>

              <p className="auth-premium-eyebrow">
                Transporte intermunicipal
              </p>

              <h2 className="auth-premium-visual-title">

                {register
                  ? 'Comienza una nueva aventura.'
                  : 'Tu próximo destino te espera.'}

              </h2>

              <p className="auth-premium-visual-subtitle">

                {register

                  ? 'Crea tu cuenta y descubre una manera más sencilla de viajar por Colombia.'

                  : 'Accede a tus reservas, consulta tus tiquetes y prepara tu próximo viaje con ViajaYa.'}

              </p>

            </div>

            {/* BUS REALISTA */}

            <div className="auth-premium-bus-stage">

              <div
                className="auth-premium-bus-glow"
                aria-hidden="true"
              />

              <div
                className="auth-premium-bus-ring"
                aria-hidden="true"
              />

              <img
                src="/admin-bus.png"
                alt="Bus intermunicipal ViajaYa"
                className="auth-premium-bus-image"
                fetchPriority="high"
              />

              {/* TARJETA FLOTANTE */}

              <div className="auth-premium-floating-card">

                <BusFront
                  size={24}
                  color="#356d91"
                />

                <strong>
                  Viaja a tu manera
                </strong>

                <p>
                  Tu destino comienza con
                  una buena elección.
                </p>

              </div>

            </div>

            {/* BENEFICIOS */}

            <div className="auth-premium-features">

              <div className="auth-premium-feature">

                <MapPin
                  size={23}
                  color="#356d91"
                />

                <strong>
                  Explora Colombia
                </strong>

                <span>
                  Consulta rutas y destinos.
                </span>

              </div>

              <div className="auth-premium-feature">

                <Ticket
                  size={23}
                  color="#356d91"
                />

                <strong>
                  Elige tu asiento
                </strong>

                <span>
                  Reserva tu ubicación preferida.
                </span>

              </div>

              <div className="auth-premium-feature">

                <ShieldCheck
                  size={23}
                  color="#356d91"
                />

                <strong>
                  Gestiona tus viajes
                </strong>

                <span>
                  Consulta compras y cancelaciones.
                </span>

              </div>

            </div>

          </section>

          {/* =====================================
              FORMULARIO DERECHO
              ===================================== */}

          <section className="auth-premium-panel">

            <p className="auth-premium-eyebrow">
              Mi cuenta · ViajaYa
            </p>

            <h1 className="auth-premium-title">

              {register
                ? 'Crear cuenta'
                : 'Bienvenido de nuevo'}

            </h1>

            <p
              style={{
                marginBottom: 20,
                color: '#526a7c',
                fontSize: 14,
              }}
            >

              {register

                ? 'Regístrate para comenzar a disfrutar de ViajaYa.'

                : 'Inicia sesión para continuar con tus viajes.'}

            </p>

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

                  /* INICIO DE SESION REAL CON CLERK */

                  <SignIn
                    routing="path"
                    path="/ingresar"
                    signUpUrl="/registro"
                  />

                )

              ) : (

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