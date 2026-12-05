import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import { Menu, X, ArrowUpRight, ArrowUp, BusFront } from 'lucide-react'

import {
  AccessProvider,
  AuthPage,
  type Access,
} from './auth/Access'

import { Home } from './pages/Home'
import { Destinos } from './pages/Destinos'
import { ErrorBoundary } from './components/ErrorBoundary'
import { AdminNotifications } from './components/AdminNotifications'

import {
  LinkButton,
  Title,
} from './components/UI'

import { useNavigation } from './hooks/useNavigation'

import type { Trip } from './types/travel'

import { go } from './utils/format'

import './admin-layout.css'
import logo from './assets/images/viajaya-logo.webp'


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
const Assistant = lazy(() =>
  import('./components/Assistant').then((m) => ({ default: m.Assistant })),
)

function Platform({ access }: { access: Access }) {
  const requestedPage = useNavigation()

  const [menu, setMenu] = useState(false)

  const [trip, setTrip] = useState<Trip | null>(null)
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
      requestedPage === 'sesion'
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
        sesion: 'Acceso a tu cuenta',
        destinos: 'Destinos y rutas',
      }[page] || 'Página') + ' · ViajaYa'
  }, [page])

  const choose = (value: Trip) => {
    setTrip(value)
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
    content = <Perfil token={access.token} />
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
      <Gestion token={access.token} />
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

      {/* ENCABEZADO PRINCIPAL */}

      <header className="site-header">
        <div className="wrap nav">

          {/* Logo de ViajaYa */}

          <a
            href={isAdmin ? '#admin' : '#inicio'}
            aria-label={
              isAdmin
                ? 'ViajaYa, administración'
                : 'ViajaYa, inicio'
            }
          >
             <img
              className="logo"
              src={logo}
              alt="ViajaYa"
              width={600}
              height={201}
            />
          </a>

          {/* Menú para dispositivos móviles */}

          <button
            className="menu icon"
            aria-expanded={menu}
            aria-label="Menú"
            onClick={() => setMenu(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>

          <nav
            className={menu ? 'open' : ''}
            aria-label="Navegación principal"
          >

            {/* Navegación según el rol */}

            {isAdmin ? (
              <a
                href="#admin"
                aria-current="page"
              >
                Administración
              </a>
            ) : (
              <>
                <a href="#inicio">
                  Buscar viajes
                </a>

                <a href="#destinos" onClick={() => setMenu(false)}>
                  Destinos
                </a>

                {member?.role === 'cliente' && (
                  <a href="#cuenta">
                    Mis viajes
                  </a>
                )}
                
                {member?.role === 'cliente' && (
                    <a href="#perfil">
                      Mi perfil
                    </a>
                  )}
              </>
            )}

            {/* Usuario autenticado */}

            {member ? (
              <>

                {/* =====================================
                    CAMPANA DE NOTIFICACIONES
                    EXCLUSIVA DEL ADMINISTRADOR
                    ===================================== */}

                {isAdmin &&
                  access.token && (
                    <AdminNotifications
                      key={member.email || member.name}
                      token={access.token}
                      account={member.email}
                    />
                  )}

                {/* Foto y controles del usuario */}

                {access.controls}


              </>
            ) : (
              <>

                {/* Usuario sin autenticación */}

                <a href="#ingresar">
                  Ingresar
                </a>

                <a
                  className="button"
                  href="#registro"
                >
                  Crear cuenta

                  <ArrowUpRight size={16} />
                </a>
              </>
            )}
          </nav>
        </div>
      </header>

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

      {/* PIE DE PÁGINA */}
      <footer className={page === 'inicio' ? 'home-footer' : 'wrap'}>
        <div className="home-footer-brand">
          <a className="home-footer-logo" href="#contenido" aria-label="ViajaYa, volver al inicio">
            <img src={logo} alt="ViajaYa" />
          </a>
          <p>Conectamos destinos, acercamos caminos.</p>
        </div>

        <nav className="home-footer-nav" aria-label="Navegación del pie de página">
          <a href="#destinos">Destinos</a>
          <a href="#buscar">Buscar viajes</a>
        </nav>

        <div className="home-footer-meta">
          <span>Transporte intermunicipal · Colombia</span>
          <span>© {new Date().getFullYear()} ViajaYa</span>
        </div>

        <button
          className="home-footer-top"
          type="button"
          aria-label="Volver arriba"
          onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
        >
          <ArrowUp size={17} />
        </button>
      </footer>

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