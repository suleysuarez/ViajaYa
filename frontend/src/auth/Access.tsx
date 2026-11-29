import { useState, type ReactNode } from 'react'
import {
  ClerkProvider,
  SignIn,
  SignUp,
  UserButton,
  useAuth,
  useUser,
} from "@clerk/react"
import { esES } from '@clerk/localizations'
import type { Member, Role } from '../types/travel'
import { Notice, Title } from '../components/UI'
const demoEnabled = import.meta.env.VITE_DEMO_MODE === 'true'
const key = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY
export type Access = {
  member: Member | null
  demo: boolean
  configured: boolean
  controls: ReactNode
  enter?: (role: Role) => void
  exit?: () => void
}
type Render = (access: Access) => ReactNode
function ClerkSession({ render }: { render: Render }) {
  const { isLoaded, isSignedIn } = useAuth()
  const { user } = useUser()
  if (!isLoaded)
    return (
      <main className="wrap section" role="status">
        Cargando sesión…
      </main>
    )
  const role = user?.publicMetadata?.rol === 'ADMIN' ? 'admin' : 'cliente'
  const member: Member | null =
    isSignedIn && user
      ? {
          name: user.fullName || user.firstName || 'Viajero',
          email: user.primaryEmailAddress?.emailAddress,
          role,
        }
      : null
  return render({
    member,
    demo: false,
    configured: true,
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
        signInFallbackRedirectUrl="/#cuenta"
        signUpFallbackRedirectUrl="/#cuenta"
      >
        <ClerkSession render={render} />
      </ClerkProvider>
    );
  return render({
    member: role
      ? {
          name: role === 'admin' ? 'Administración demo' : 'Viajero demo',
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
          <SignUp routing="path" path="/registro" signInUrl="/ingresar" />
        ) : (
          <SignIn routing="path" path="/ingresar" signUpUrl="/registro" />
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
