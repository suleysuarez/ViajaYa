import { lazy, Suspense, useEffect, useState } from 'react'
import { Menu, X, ArrowUpRight } from 'lucide-react'

import {
  AccessProvider,
  AuthPage,
  type Access,
} from './auth/Access'

import { Home } from './pages/Home'
import { AdminNotifications } from './components/AdminNotifications'

import {
  Notice,
  LinkButton,
  Title,
} from './components/UI'

import { useNavigation } from './hooks/useNavigation'

import {
  sampleTrips,
  seatsFor,
  refundRate,
} from './data/demo'

import type {
  Purchase,
  Trip,
  Passenger,
  Payment,
} from './types/travel'

import { go } from './utils/format'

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
const Checkout = lazy(() =>
  import('./pages/Checkout').then((m) => ({ default: m.Checkout })),
)
const Account = lazy(() =>
  import('./pages/Account').then((m) => ({ default: m.Account })),
)
const Assistant = lazy(() =>
  import('./components/Assistant').then((m) => ({ default: m.Assistant })),
)

function Platform({ access }: { access: Access }) {
  const requestedPage = useNavigation()

  const [menu, setMenu] = useState(false)
  const [error, setError] = useState('')

  const [trips] = useState<Trip[]>(() =>
    access.demo ? sampleTrips() : [],
  )

  const [orders, setOrders] = useState<Purchase[]>([])
  const [payments, setPayments] = useState<Payment[]>([])

  const [trip, setTrip] = useState<Trip | null>(null)
  const [orderId, setOrderId] = useState('')

  const order = orders.find((o) => o.id === orderId)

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
    setError('')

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
      }[page] || 'Página') + ' · ViajaYa'
  }, [page])

  /* =========================================
     EXPIRACIÓN DE RESERVAS
     ========================================= */

  useEffect(() => {
    if (!orders.some((o) => o.state === 'Pendiente')) {
      return
    }

    const timer = setInterval(() => {
      const now = Date.now()

      setOrders((old) =>
        old.some(
          (o) =>
            o.state === 'Pendiente' &&
            o.expires <= now,
        )
          ? old.map((o) =>
              o.state === 'Pendiente' &&
              o.expires <= now
                ? {
                    ...o,
                    state: 'Expirada',
                  }
                : o,
            )
          : old,
      )
    }, 500)

    return () => clearInterval(timer)
  }, [orders])

  /* =========================================
     SELECCIONAR VIAJE
     ========================================= */

  const choose = (value: Trip) => {
    setTrip(value)
    setOrderId('')
    go('comprar')
  }

  /* =========================================
     RESERVAR ASIENTOS
     ========================================= */

  function reserve(passengers: Passenger[]) {
    if (!access.demo || !trip || !access.member) {
      return
    }

    const free = seatsFor(trip, orders)
      .filter((s) => s.state === 'Libre')
      .map((s) => s.number)

    if (
      trip.departure <= Date.now() ||
      !passengers.length ||
      passengers.length > 5 ||
      !passengers.every((p) => free.includes(p.seat))
    ) {
      setError(
        'La selección ya no está disponible. Vuelve a buscar el viaje.',
      )

      return
    }

    const id = crypto.randomUUID()
      .slice(0, 8)
      .toUpperCase()

    setOrders((old) => [
      ...old,
      {
        id,
        trip,
        passengers,
        expires: Date.now() + 600000,
        state: 'Pendiente',
        cancelled: [],
        refunds: 0,
      },
    ])

    setOrderId(id)
  }

  /* =========================================
     PROCESAR PAGOS DE DEMOSTRACIÓN
     ========================================= */

  function pay(
    method: string,
    result: Payment['result'],
  ) {
    if (
      !access.demo ||
      !access.member ||
      !order ||
      order.state !== 'Pendiente' ||
      order.expires <= Date.now()
    ) {
      return
    }

    const entry = {
      purchase: order.id,
      method,
      result,
      time: Date.now(),
    }

    setPayments((old) => {
      const pending = old.findIndex(
        (p) =>
          p.purchase === order.id &&
          p.result === 'Pendiente',
      )

      return pending < 0
        ? [...old, entry]
        : old.map((p, i) =>
            i === pending
              ? {
                  ...entry,
                  method: p.method,
                }
              : p,
          )
    })

    if (result === 'Aprobado') {
      setOrders((old) =>
        old.map((o) =>
          o.id === order.id
            ? {
                ...o,
                state: 'Pagada',
                paidAt: Date.now(),
              }
            : o,
        ),
      )
    }
  }

  /* =========================================
     CANCELACIÓN DE TIQUETES
     ========================================= */

  function cancel(id: string, seat: number) {
    if (!access.demo || !access.member) return

    setOrders((old) =>
      old.map((o) => {
        const passenger = o.passengers.find(
          (p) => p.seat === seat,
        )

        if (
          o.id !== id ||
          !passenger ||
          o.state !== 'Pagada' ||
          o.cancelled.includes(seat) ||
          o.trip.departure <= Date.now()
        ) {
          return o
        }

        return {
          ...o,

          cancellations: [
            ...(o.cancellations || []),
            {
              time: Date.now(),
              amount:
                passenger.price *
                refundRate(o.trip.departure),
            },
          ],

          cancelled: [...o.cancelled, seat],

          refunds:
            o.refunds +
            passenger.price *
              refundRate(o.trip.departure),
        }
      }),
    )
  }

  const member = access.member

  let content

  /* =========================================
     PÁGINA PRINCIPAL
     ========================================= */

  if (page === 'inicio') {
    content = (
      <Home
        demo={access.demo}
        trips={trips}
        orders={orders}
        choose={choose}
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
    trip &&
    !access.demo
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
    !access.demo &&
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
    !access.demo &&
    access.token
  ) {
    content = <Perfil token={access.token} />
  }

  /* =========================================
     CUENTA EN MODO DEMOSTRACIÓN
     ========================================= */

  else if (
    page === 'cuenta' &&
    member?.role === 'cliente'
  ) {
    content = (
      <>
        {trip && !order && (
          <div className="wrap">
            <LinkButton href="comprar">
              Continuar con el viaje seleccionado
            </LinkButton>
          </div>
        )}

        <Account
          member={member}
          orders={orders}
          demo={access.demo}
          cancel={cancel}
          resume={(o) => {
            setTrip(o.trip)
            setOrderId(o.id)
            go('comprar')
          }}
        />
      </>
    )
  }

  /* =========================================
     COMPRA EN MODO DEMOSTRACIÓN
     ========================================= */

  else if (
    page === 'comprar' &&
    trip &&
    access.demo &&
    member?.role === 'cliente'
  ) {
    content = (
      <Checkout
        key={trip.id}
        trip={trip}
        orders={orders}
        order={order}
        reserve={reserve}
        pay={pay}
        payment={payments
          .filter((p) => p.purchase === orderId)
          .slice(-1)[0]}
        abandon={() =>
          setOrders((old) =>
            old.map((o) =>
              o.id === orderId &&
              o.state === 'Pendiente'
                ? {
                    ...o,
                    state: 'Abandonada',
                  }
                : o,
            ),
          )
        }
      />
    )
  }

  /* =========================================
     PANEL ADMINISTRATIVO REAL
     ========================================= */

  else if (
    page === 'admin' &&
    member?.role === 'admin' &&
    !access.demo &&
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
              src="/viajaya-420.webp"
              alt="ViajaYa"
              width={420}
              height={140}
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

                <a
                  href="#inicio"
                  onClick={() => {
                    setMenu(false)

                    setTimeout(
                      () =>
                        document
                          .getElementById('destinos')
                          ?.scrollIntoView(),
                      60,
                    )
                  }}
                >
                  Destinos
                </a>

                {member?.role === 'cliente' && (
                  <a href="#cuenta">
                    Mis viajes
                  </a>
                )}
                
                {member?.role === 'cliente' &&
                  !access.demo && (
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
                  !access.demo &&
                  access.token && (
                    <AdminNotifications
                      key={member.email || member.name}
                      token={access.token}
                      account={member.email}
                    />
                  )}

                {/* Foto y controles del usuario */}

                {access.controls}

                {/* Cerrar sesión en modo demo */}

                {access.exit && (
                  <button
                    className="secondary"
                    onClick={() => {
                      access.exit?.()
                      setTrip(null)
                      setOrderId('')
                      go('inicio')
                    }}
                  >
                    Salir
                  </button>
                )}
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

      {/* Indicador de modo demostración */}

      {access.demo && (
        <div className="demo-strip" role="region" aria-label="Modo demostración">
          Modo demostración · Datos ficticios de esta sesión
        </div>
      )}

      {/* CONTENIDO PRINCIPAL */}

      <div
        id="contenido"
        tabIndex={-1}
        className={
          isAdmin ? 'admin-shell' : undefined
        }
      >
        {error && (
          <div className="wrap">
            <Notice>{error}</Notice>
          </div>
        )}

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

      <footer className="wrap">
        <span>ViajaYa</span>

        <span>
          Transporte intermunicipal · Colombia
        </span>
      </footer>

      {/* ASISTENTE PARA CLIENTES Y VISITANTES */}

      {!isAdmin &&
        (page === 'inicio' ||
          page === 'cuenta') && (
                  <Suspense fallback={null}>
            <Assistant
              key={member?.role || 'publico'}
              registered={Boolean(member)}
              token={access.token}
              demo={access.demo}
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
    <AccessProvider
      render={(access) => (
        <Platform access={access} />
      )}
    />
  )
}