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
import { Notice, Title } from '../components/UI'
import { apiRequest, type Token } from '../services/api'

type AuthenticatedUser = {
  clerk_user_id: string
  rol: 'ADMINISTRADOR' | 'CLIENTE'
}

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

function ClerkSession({ render }: { render: Render }) {
  const { isLoaded, isSignedIn, getToken, sessionId } = useAuth()
  const { user } = useUser()

  const [verification, setVerification] = useState<{
    sessionId: string
    data: AuthenticatedUser | null
    error?: string
  } | null>(null)

  useEffect(() => {
    if (!isLoaded || !isSignedIn || !sessionId) {
      setVerification(null)
      return
    }

    const controller = new AbortController()

    apiRequest<AuthenticatedUser>(
      '/acceso/me',
      () => getToken({ skipCache: true }),
    )
      .then((data) => {
        if (!controller.signal.aborted) {
          setVerification({ sessionId, data })
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setVerification({
            sessionId,
            data: null,
            error: 'No se pudo verificar la sesión con el servidor.',
          })
        }
      })

    return () => controller.abort()
  }, [isLoaded, isSignedIn, sessionId, getToken])

  if (
    !isLoaded ||
    (
      isSignedIn &&
      (!user || !verification || verification.sessionId !== sessionId)
    )
  ) {
    return (
      <main className="wrap section" role="status">
        Verificando sesión...
      </main>
    )
  }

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
          No se pudo verificar la sesión con el servidor.
        </Notice>

        <button onClick={() => window.location.reload()}>
          Reintentar
        </button>

        <UserButton />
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
    demo: false,
    configured: true,
    token: getToken,
    controls: member ? <UserButton /> : null,
  })
}

export function AccessProvider({ render }: { render: Render }) {
  const [role, setRole] = useState<Role | null>(null)

  if (!demoEnabled && key)
    return (
      <ClerkProvider
        publishableKey={key}
        localization={esES}
        appearance={{
          variables: {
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

  return render({
    member: role
      ? {
          name: role === 'admin'
            ? 'Administración demo'
            : 'Viajero demo',
          role,
        }
      : null,
    demo: demoEnabled,
    configured: false,
    controls: null,
    enter: demoEnabled ? setRole : undefined,
    exit: () => setRole(null),
  })
}

export function AuthPage({
  access,
  register,
}: {
  access: Access
  register: boolean
}) {
  return (
    <main className="wrap narrow section">
      <Title
        label="Mi cuenta"
        title={register ? 'Crear cuenta' : 'Iniciar sesión'}
      />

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
              Entrar como {role === 'admin' ? 'administrador' : 'cliente'} de
              prueba
            </button>
          ))}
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