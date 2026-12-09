import { lazy, Suspense, useCallback, useEffect, useState } from 'react'

import {
  AccessProvider,
  AuthPage,
  type Access,
} from './auth/Access'
import { RecuperarContrasena } from './auth/RecuperarContrasena'

import { Home } from './pages/Home'
import { ErrorBoundary } from './components/ErrorBoundary'
import { SiteHeader } from './components/SiteHeader'

import {
  LinkButton,
  Title,
} from './components/UI'

import { useNavigation } from './hooks/useNavigation'

import type { Search, Trip } from './types/travel'

import { go } from './utils/format'
import { ROUTES } from './constants/routes'

import './admin-layout.css'


/* =========================================
   PANTALLAS CON CARGA DIFERIDA
   Cada una se descarga solo cuando el usuario entra a ella.
   La página de inicio (Home) se mantiene en el paquete principal
   porque es la primera que se ve.
   ========================================= */

const Gestion = lazy(() =>
  import('./pages/Gestion').then((m) => ({ default: m.Gestion })),
)
const MisCompras = lazy(() =>
  import('./pages/MisCompras').then((m) => ({ default: m.MisCompras })),
)
const Perfil = lazy(() =>
  import('./pages/Perfil').then((m) => ({ default: m.Perfil })),
)
const PurchaseFlow = lazy(() =>
  import('./components/PurchaseFlow').then((m) => ({ default: m.PurchaseFlow })),
)
const Destinos = lazy(() =>
  import('./pages/Destinos').then((m) => ({ default: m.Destinos })),
)
const Assistant = lazy(() =>
  import('./components/Assistant').then((m) => ({ default: m.Assistant })),
)

function Platform({ access }: { access: Access }) {
  const requestedPage = useNavigation()

  const [menu, setMenu] = useState(false)
  const [adminSidebarExpanded, setAdminSidebarExpanded] = useState(true)

  const [trip, setTrip] = useState<Trip | null>(null)
  const [tripSearch, setTripSearch] = useState<Search | null>(null)
  const [destinationRoute, setDestinationRoute] = useState<{ origin: string; destination: string } | null>(null)
  const clearDestinationRoute = useCallback(() => setDestinationRoute(null), [])

  const role = access.member?.role
  const isAdmin = role === 'admin'
  const page = isAdmin ? 'admin' : requestedPage

  /* =========================================
     REDIRECCIÓN SEGÚN EL ROL
     ========================================= */

  useEffect(() => {
    if (isAdmin && requestedPage !== 'admin') {
      window.location.hash = 'admin'
    } else if (
      role === 'cliente' &&
      (requestedPage === 'sesion' || requestedPage === 'recuperar-contrasena')
    ) {
      window.location.hash = 'cuenta'
    }
  }, [isAdmin, requestedPage, role])

  /* =========================================
     TÍTULO Y NAVEGACIÓN
     ========================================= */

  useEffect(() => {
    setMenu(false)

    document.title =
      ({
        inicio: 'Busca tu viaje',
        cuenta: 'Mis viajes',
        perfil: 'Mi perfil',
        admin: 'Administración',
        comprar: 'Compra de tiquetes',
        registro: 'Crear cuenta',
        ingresar: 'Iniciar sesión',
        'recuperar-contrasena': 'Recuperar contraseña',
        sesion: 'Acceso a tu cuenta',
        destinos: 'Destinos y rutas',
      }[page] || 'Página') + ' · ViajaYa'
  }, [page])

  const choose = (value: Trip, search: Search) => {
    setTrip(value)
    setTripSearch({ ...search })
    go('comprar')
  }

  const member = access.member

  let content

  /* =========================================
     PÁGINA PRINCIPAL
     ========================================= */

  if (page === 'destinos') {
    content = (
      <Destinos
        onSelectRoute={(origin, destination) => {
          setDestinationRoute({ origin, destination })
          go('inicio')
        }}
      />
    )
  }

  else if (page === 'inicio') {
    content = (
      <Home
        choose={choose}
        initialRoute={destinationRoute}
        onInitialRouteConsumed={clearDestinationRoute}
      />
    )
  }

  /* =========================================
     AUTENTICACIÓN
     ========================================= */

  else if (page === 'recuperar-contrasena') {
    content = member ? (
      <main className="wrap section">
        <Title
          label="Cuenta"
          title="Sesión iniciada"
        />
        <LinkButton href={isAdmin ? 'admin' : 'cuenta'}>
          Ir a mi panel
        </LinkButton>
      </main>
    ) : (
      <RecuperarContrasena configured={access.configured} />
    )
  }

  else if (
    page === 'ingresar' ||
    page === 'registro'
  ) {
    content = member ? (
      <main className="wrap section">
        <Title
          label="Cuenta"
          title="Sesión iniciada"
        />

        <LinkButton
          href={trip ? 'comprar' : 'cuenta'}
        >
          {trip ? 'Continuar compra' : 'Mis viajes'}
        </LinkButton>
      </main>
    ) : (
      <AuthPage
        access={access}
        register={page === 'registro'}
      />
    )
  }

  /* =========================================
     MAPA DE ASIENTOS REAL
     ========================================= */

  else if (
    page === 'comprar' &&
    trip
  ) {
    content = (
        <PurchaseFlow
        key={trip.id}
        initialTrip={trip}
        initialSearch={tripSearch ?? undefined}
        token={member ? access.token : undefined}
        onPurchased={() => go('cuenta')}
      />
    )
  }

  /* =========================================
     PROTECCIÓN DE VISTAS
     ========================================= */

  else if (
    ['cuenta', 'perfil', 'comprar', 'admin', 'sesion']
      .includes(page) &&
    !member
  ) {
    content = (
      <main className="wrap narrow section">
        <Title
          label="Acceso a tu cuenta"
          title="Inicia sesión para continuar"
        />

        <LinkButton href="ingresar">
          Iniciar sesión
        </LinkButton>
      </main>
    )
  }

  /* =========================================
     COMPRAS REALES DEL CLIENTE
     ========================================= */

  else if (
    page === 'cuenta' &&
    member?.role === 'cliente' &&
    access.token
  ) {
    content = (
      <MisCompras
        token={access.token}
        selected={Boolean(trip)}
      />
    )
  }
    /* =========================================
     PERFIL REAL DEL CLIENTE
     ========================================= */

  else if (
    page === 'perfil' &&
    member?.role === 'cliente' &&
    access.token
  ) {
    content = (
      <Perfil
        token={access.token}
        profileImageUrl={access.profileImageUrl}
        updateProfileImage={access.updateProfileImage}
        removeProfileImage={access.removeProfileImage}
      />
    )
  }

  /* =========================================
     PANEL ADMINISTRATIVO REAL
     ========================================= */

  else if (
    page === 'admin' &&
    member?.role === 'admin' &&
    access.token
  ) {
    content = (
      <Gestion
        token={access.token}
        sidebarExpanded={adminSidebarExpanded}
        onToggleSidebar={() => setAdminSidebarExpanded((current) => !current)}
      />
    )
  }



  /* =========================================
     PÁGINA NO ENCONTRADA
     ========================================= */

  else {
    content = (
      <main className="wrap section">
        <Title
          label="ViajaYa"
          title={
            page === 'admin'
              ? 'Acceso exclusivo de administración'
              : page === 'comprar'
                ? 'Selecciona primero un viaje'
                : 'Página no encontrada'
          }
        />

        <LinkButton href="inicio">
          Volver al buscador
        </LinkButton>
      </main>
    )
  }

  /* =========================================
     ESTRUCTURA PRINCIPAL DE VIAJAYA
     ========================================= */

  return (
    <>
      <a
        className="skip"
        href="#contenido"
        onClick={(e) => {
          e.preventDefault()

          document
            .getElementById('contenido')
            ?.focus()
        }}
      >
        Saltar al contenido
      </a>

      {/* Encabezado global compartido (p?blico, auth, cliente y admin). */}
      <SiteHeader
        page={page}
        member={member}
        isAdmin={isAdmin}
        menu={menu}
        setMenu={setMenu}
        controls={access.controls}
        token={access.token}
        sidebarExpanded={adminSidebarExpanded}
        onToggleSidebar={() => setAdminSidebarExpanded((current) => !current)}
      />

      {/* CONTENIDO PRINCIPAL */}

      <div
        id="contenido"
        tabIndex={-1}
        className={
          isAdmin ? 'admin-shell' : undefined
        }
      >
               <Suspense
          fallback={
            <main className="wrap section">
              <p role="status">Cargando…</p>
            </main>
          }
        >
          {content}
        </Suspense>
      </div>

      {/* Pie de página de la página principal. */}
      {page === 'inicio' && (
        <footer className="home-footer">
          <div className="home-footer-brand">
            <a href={ROUTES.inicio} className="home-footer-wordmark" aria-label="ViajaYa, volver al inicio">
              <span className="home-footer-brand-dot" aria-hidden="true" />
              ViajaYa
            </a>
            <span className="home-footer-divider" aria-hidden="true" />
            <p>Transporte intermunicipal claro, cómodo y sin sorpresas</p>
          </div>

          <div className="home-footer-nav" aria-label="Información de ViajaYa">
            <span>Explora destinos</span>
            <span>Compara horarios</span>
            <span>Viaja a tu manera</span>
          </div>
        </footer>
      )}

      {/* ASISTENTE PARA CLIENTES Y VISITANTES */}

      {!isAdmin &&
        (page === 'inicio' ||
          page === 'destinos' ||
          page === 'cuenta') && (
                  <Suspense fallback={null}>
            <Assistant
              key={member?.role || 'publico'}
              registered={Boolean(member)}
              token={access.token}
            />
          </Suspense>
        )}
    </>
  )
}

/* =========================================
   COMPONENTE PRINCIPAL
   ========================================= */

export default function App() {
  return (
    <ErrorBoundary>
      <AccessProvider
        render={(access) => (
          <Platform access={access} />
        )}
      />
    </ErrorBoundary>
  )
}