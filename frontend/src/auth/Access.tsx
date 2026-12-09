/**
 * Módulo: Access
 * Autor: [pendiente]
 * Descripción: Proveedor de autenticación con Clerk y pantalla de acceso ViajaYa.
 * Modificado por: Antigravity
 */
import { useEffect, useState, type ReactNode } from 'react'
import { AlertCircle, ArrowLeft, Headset, RefreshCw, ShieldAlert } from 'lucide-react'
import { ClerkProvider, SignIn, SignUp, UserButton, useAuth, useUser } from '@clerk/react'
import { esES } from '@clerk/localizations'
import type { Member } from '../types/travel'
import { Notice } from '../components/UI'
import { apiRequest, ApiError, type Token } from '../services/api'
import { go } from '../utils/format'
import { ROUTES, AUTH_REDIRECT_URL } from '../constants/routes'
import logo from '../assets/images/viajaya-logo-600.webp'
import { SessionSkeleton } from './SessionSkeleton'
import '../pages/auth-premium.css'
import './account-management.css'

type AuthenticatedUser = {
  clerk_user_id: string
  rol: 'ADMINISTRADOR' | 'CLIENTE'
}

const key = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY

function shouldDisableClerkDevWarnings(): boolean {
  const isDevKey = Boolean(key?.startsWith('pk_test_'))
  if (!isDevKey) return false

  const envValue = import.meta.env.VITE_CLERK_OCULTAR_AVISO_DEV
  if (envValue !== undefined) {
    return envValue === 'true'
  }

  return true
}

const clerkAppearance = {
  layout: {
  },
  options: {
    unsafe_disableDevelopmentModeWarnings: shouldDisableClerkDevWarnings(),
  },
  theme: 'simple',
  variables: {
    colorPrimary: '#e4002b',
    colorPrimaryForeground: '#ffffff',
    colorForeground: '#0f2a47',
    colorMutedForeground: '#475569',
    colorBackground: '#ffffff',
    colorInput: 'rgba(255, 255, 255, 0.46)',
    colorInputForeground: '#0f2a47',
    colorDanger: '#b42318',
    colorRing: '#0f2a47',
    borderRadius: '12px',
    fontFamily: 'Manrope Variable, sans-serif',
    colorNeutral: '#475569',
    colorAlphaShade: '#0f2a47',
  },
  elements: {
    userProfileRoot: {
      backgroundColor: '#ffffff',
      color: '#0f2a47',
      colorScheme: 'light',
    },
    userProfileNavbar: {
      backgroundColor: '#f1f3f4',
      color: '#475569',
      borderRight: '1px solid #d9e2e8',
    },
    userProfilePage: {
      backgroundColor: '#ffffff',
      color: '#0f2a47',
    },
    navbarButton: {
      color: '#475569',
      backgroundColor: 'transparent',
      borderRadius: '12px',
    },
    headerTitle: {
      color: '#0f2a47',
    },
    headerSubtitle: {
      color: '#475569',
    },
    profileSectionTitle: {
      color: '#0f2a47',
    },
    profileSectionPrimaryButton: {
      color: '#ffffff',
      backgroundColor: '#e4002b',
      borderColor: '#e4002b',
    },
    formButtonPrimary: {
      color: '#ffffff',
      backgroundColor: '#e4002b',
      borderColor: '#e4002b',
    },
    rootBox: {
      width: '100%',
      maxWidth: '100%',
    },
    cardBox: {
      width: '100%',
      maxWidth: '100%',
      backgroundColor: 'transparent',
      boxShadow: 'none',
      border: 'none',
      overflow: 'visible',
    },
    card: {
      width: '100%',
      maxWidth: '100%',
      padding: 0,
      gap: '20px',
      backgroundColor: 'transparent',
      boxShadow: 'none',
      border: 'none',
    },
    main: {
      gap: '20px',
    },
    form: {
      gap: '20px',
    },
    headerTitle: {
      color: '#0f2a47',
      fontSize: '32px',
      fontWeight: 800,
      letterSpacing: '-0.02em',
    },
    headerSubtitle: {
      color: '#475569',
      fontSize: '15px',
    },
    socialButtonsBlockButton: {
      minHeight: '52px',
      borderRadius: '12px',
      overflow: 'visible',
    },
    socialButtonsBlockButtonBadge: {
      position: 'static',
      marginInlineStart: 'auto',
      padding: '4px 10px',
      borderRadius: '999px',
      backgroundColor: '#9cc6e0',
      color: '#0f2a47',
      fontSize: '12px',
      fontWeight: 600,
    },
    formFieldLabel: {
      color: '#0f2a47',
      fontSize: '13px',
      fontWeight: 700,
    },
    formFieldInput: {
      minHeight: '52px',
      borderRadius: '12px',
      color: '#0f2a47',
    },
    otpCodeFieldInput: {
      minHeight: '52px',
      borderRadius: '12px',
      color: '#0f2a47',
    },
    formButtonPrimary: {
      minHeight: '52px',
      borderRadius: '12px',
      backgroundColor: '#e4002b',
      color: '#ffffff',
      fontWeight: 700,
      boxShadow: 'none',
    },
    footerAction: {
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      gap: '6px',
    },
    footerActionText: {
      color: '#0f2a47',
      fontSize: '14px',
    },
    footerActionLink: {
      color: '#c70025',
      fontSize: '14px',
      fontWeight: 700,
      textDecoration: 'underline',
      textUnderlineOffset: '3px',
    },
    userProfileRoot: {
      colorScheme: 'light',
      backgroundColor: '#ffffff',
      color: '#0f172a',
    },
    userProfileNavbar: {
      backgroundColor: '#f1f3f4',
      color: '#475569',
      borderRight: '1px solid #d9e2e8',
    },
    userProfilePage: {
      backgroundColor: '#ffffff',
      color: '#0f172a',
    },
    userProfilePageScrollBox: {
      backgroundColor: '#ffffff',
      color: '#0f172a',
    },
    userProfilePageContent: {
      backgroundColor: '#ffffff',
      color: '#0f172a',
    },
    navbarButton: {
      color: '#475569',
      backgroundColor: 'transparent',
    },
    navbarButtonIcon: {
      color: '#64748b',
    },
    userButtonBox: {
      display: 'flex',
      alignItems: 'center',
    },
    userButtonTrigger: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: '8px',
      minHeight: '42px',
      padding: '4px 9px 4px 5px',
      border: '1px solid rgba(156, 198, 224, 0.65)',
      borderRadius: '999px',
      backgroundColor: '#ffffff',
      boxShadow: '0 2px 8px rgba(15, 23, 42, 0.06)',
    },
    userButtonAvatarBox: {
      width: '30px',
      height: '30px',
    },
    userButtonOuterIdentifier: {
      color: '#334155',
      fontSize: '12px',
      fontWeight: 700,
    },
  },
}

export type Access = {
  member: Member | null
  configured: boolean
  token?: Token
  controls: ReactNode
  profileImageUrl?: string
  updateProfileImage?: (file: File) => Promise<void>
  removeProfileImage?: () => Promise<void>
}

type Render = (access: Access) => ReactNode

function verificationMessage(error: unknown): string {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 401:
        return 'Tu sesión ha expirado o ya no es válida. Vuelve a iniciar sesión para continuar.'
      case 403:
        return 'Tu cuenta no tiene permisos para acceder a esta sección.'
      case 409:
        return 'Este correo está asociado a otra cuenta. Ingresa con tu cuenta original.'
      case 429:
        return 'Has realizado demasiados intentos. Espera unos minutos y vuelve a intentarlo.'
      default:
        if (error.status >= 500) {
          return 'El servidor presenta dificultades en este momento. Inténtalo de nuevo en unos minutos.'
        }
    }
  }
  return 'No pudimos conectar con el servidor para validar tu sesión. Comprueba tu conexión e inténtalo de nuevo.'
}

function ClerkSession({ render }: { render: Render }) {
  const { isLoaded, isSignedIn, getToken, signOut, sessionId } = useAuth()
  const { user } = useUser()
  const [retryAttempt, setRetryAttempt] = useState(0)
  const [verification, setVerification] = useState<{
    sessionId: string
    data: AuthenticatedUser | null
    error?: string
    status?: number
    conflict?: boolean
  } | null>(null)

  useEffect(() => {
    if (!isLoaded || !isSignedIn || !sessionId) {
      setVerification(null)
      return
    }

    const controller = new AbortController()
    const timeout = window.setTimeout(() => {
      controller.abort()
      setVerification({
        sessionId,
        data: null,
        error: 'El servidor tarda demasiado en responder. Intenta nuevamente.',
      })
    }, 15000)

    apiRequest<AuthenticatedUser>(
      '/acceso/me',
      () => getToken({ skipCache: true }),
    )
      .then((data) => {
        if (!controller.signal.aborted) setVerification({ sessionId, data })
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setVerification({
            sessionId,
            data: null,
            conflict: error instanceof ApiError && error.status === 409,
            status: error instanceof ApiError ? error.status : undefined,
            error: verificationMessage(error),
          })
        }
      })

      .finally(() => window.clearTimeout(timeout))

    return () => {
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [isLoaded, isSignedIn, sessionId, getToken, retryAttempt])

  const retryVerification = () => {
    setVerification(null)
    setRetryAttempt((attempt) => attempt + 1)
  }

  if (!isLoaded || (isSignedIn && (
    !user || !verification || verification.sessionId !== sessionId
  ))) {
    return <SessionSkeleton />
  }

  const invalidRole = Boolean(
    isSignedIn && verification?.data &&
    verification.data.clerk_user_id === user?.id &&
    verification.data.rol !== 'ADMINISTRADOR' &&
    verification.data.rol !== 'CLIENTE'
  )
  const mismatchedUser = Boolean(
    isSignedIn && verification?.data &&
    verification.data.clerk_user_id !== user?.id
  )

  if (isSignedIn && (verification?.error || invalidRole || mismatchedUser)) {
    const isUnauthorized = verification?.status === 401 || mismatchedUser
    const message = verification?.error ?? (
      invalidRole
        ? 'Tu cuenta todavía no tiene un perfil habilitado en ViajaYa.'
        : 'No pudimos asociar tu sesión con tu cuenta. Inicia sesión nuevamente.'
    )

    return (
      <main className="session-error-page">
        <section className="session-error-card" role="alert" aria-labelledby="session-error-title">
          <a
            className="session-error-brand"
            href="#inicio"
            aria-label="ViajaYa, cerrar sesion e ir al inicio"
            onClick={(event) => {
              event.preventDefault()
              void signOut({ redirectUrl: '/#inicio' })
            }}
          >
            <img src={logo} alt="ViajaYa" />
          </a>

          <div className="session-error-icon" aria-hidden="true">
            <ShieldAlert size={34} strokeWidth={1.7} />
          </div>

          <p className="session-error-eyebrow">Acceso seguro</p>
          <h1 id="session-error-title">
            {verification?.conflict
              ? 'No pudimos vincular tu cuenta'
              : isUnauthorized
                ? 'Tu sesión necesita renovarse'
                : 'No pudimos verificar tu sesión'}
          </h1>
          <p className="session-error-description">
            {verification?.conflict
              ? 'Parece que este correo pertenece a una cuenta diferente. Cierra la sesión e ingresa con tu cuenta original.'
              : message}
          </p>

          <div className="session-error-notice">
            <AlertCircle size={19} aria-hidden="true" />
            <span>
              {verification?.status === 429
                ? 'Por seguridad, debes esperar antes de volver a intentarlo.'
                : verification?.status === 403 || invalidRole
                  ? 'Tu cuenta está identificada, pero el acceso no está autorizado.'
                  : 'No se ha confirmado tu identidad. Tus datos permanecen protegidos.'}
            </span>
          </div>

          {verification?.conflict || isUnauthorized || invalidRole ? (
            <button
              className="session-error-primary"
              type="button"
              onClick={() => void signOut({ redirectUrl: '/#ingresar' })}
            >
              <ArrowLeft size={17} />
              Volver al inicio de sesión
            </button>
          ) : (
            <button
              className="session-error-primary"
              type="button"
              onClick={retryVerification}

            >
              <RefreshCw size={17} />
              Reintentar conexión
            </button>
          )}

          {!verification?.conflict && !isUnauthorized && !invalidRole && (
            <button
              className="session-error-secondary"
              type="button"
              onClick={() => void signOut({ redirectUrl: '/#ingresar' })}
            >
              <ArrowLeft size={16} />
              Volver al inicio de sesión
            </button>
          )}

          <p className="session-error-help">
            <Headset size={15} aria-hidden="true" />
            ¿Necesitas ayuda? Contacta con el administrador de ViajaYa.
          </p>
        </section>
      </main>
    )
  }

  const member: Member | null =
    isSignedIn && user && verification?.data
      ? {
          name: user.fullName || user.firstName || 'Viajero',
          email: user.primaryEmailAddress?.emailAddress,
          role: verification.data.rol === 'ADMINISTRADOR' ? 'admin' : 'cliente',
        }
      : null

  return render({
    member,
    configured: true,
    token: getToken,
    controls: member ? (
      <UserButton
        showName
        appearance={clerkAppearance}
        userProfileProps={{ appearance: clerkAppearance }}
      />
    ) : null,
    profileImageUrl: user?.imageUrl,
    updateProfileImage: async (file) => { await user?.setProfileImage({ file }) },
    removeProfileImage: async () => { await user?.setProfileImage({ file: null }) },
  })
}

export function AccessProvider({ render }: { render: Render }) {
  if (key) {
    return (
      <ClerkProvider
        publishableKey={key}
        localization={esES}
        appearance={clerkAppearance}
        signInFallbackRedirectUrl={AUTH_REDIRECT_URL}
        signUpFallbackRedirectUrl={AUTH_REDIRECT_URL}
      >
        <ClerkSession render={render} />
      </ClerkProvider>
    )
  }

  return render({ member: null, configured: false, controls: null })
}

export function AuthPage({
  access,
  register,
}: {
  access: Access
  register: boolean
}) {
  return (
    <main className="auth-premium-page">
      <div className="auth-landscape" aria-hidden="true" />
      <div className="auth-premium-wrap">
        <div className="auth-premium-grid">
          <section className="auth-brand">
            <p className="auth-premium-eyebrow">Transporte intermunicipal</p>
            <h1 className="auth-brand-title">
              Comienza una nueva
              <strong>aventura.</strong>
            </h1>
            <p className="auth-brand-description">
              Descubre Colombia, elige tu destino y disfruta cada kilómetro con ViajaYa.
            </p>
          </section>

          <section
            className="auth-premium-panel"
            aria-label={register ? 'Crear cuenta' : 'Iniciar sesión'}
          >
            <div
              className="auth-premium-card"
              data-clerk-dev-hidden={shouldDisableClerkDevWarnings() ? 'true' : undefined}
              onFocusCapture={(event) => {
                const target = event.target as HTMLInputElement | HTMLButtonElement
                if ('form' in target && target.form) {
                  target.form.noValidate = true
                }
              }}
            >
              <div className="auth-card-brand">
                <img src={logo} alt="ViajaYa" width={600} height={201} />
              </div>
              {access.configured ? (
                register ? (
                  <SignUp routing="path" path="/registro" signInUrl="/ingresar" fallbackRedirectUrl={AUTH_REDIRECT_URL} signInFallbackRedirectUrl={AUTH_REDIRECT_URL} />
                ) : (
                  <>
                    <SignIn routing="path" path="/ingresar" signUpUrl="/registro" fallbackRedirectUrl={AUTH_REDIRECT_URL} signUpFallbackRedirectUrl={AUTH_REDIRECT_URL} />
                    <div className="auth-forgot-wrap">
                      <a
                        className="auth-forgot-link"
                        href={`/${ROUTES.recuperarContrasena.slice(1)}`}
                        onClick={(event) => {
                          event.preventDefault()
                          go('recuperar-contrasena')
                        }}
                      >
                        ¿Olvidó su contraseña?
                      </a>
                    </div>
                  </>
                )
              ) : (
                <Notice>
                  El acceso con Clerk requiere configurar VITE_CLERK_PUBLISHABLE_KEY.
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
