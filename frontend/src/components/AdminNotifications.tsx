import { useEffect, useRef, useState } from 'react'

import {
  Bell,
  ShoppingCart,
  CreditCard,
  Ticket,
  CheckCheck,
  RefreshCw,
  X,
  CheckCircle,
  CircleAlert,
  Clock,
} from 'lucide-react'

import { apiRequest, type Token } from '../services/api'
import { money } from '../utils/format'

import './admin-notifications.css'

type Compra = {
  id_compra: number
  fecha_compra: string
  total: number | string
  estado: string
}

type Pago = {
  id_pago: number
  id_compra: number
  fecha: string
  monto: number | string
  metodo: string
  estado: string
}

type Cancelacion = {
  id_cancelacion: number
  id_tiquete: number
  fecha_cancelacion: string
  monto_reembolso: number | string
  porcentaje_reembolso: number
}

type Notification = {
  id: string
  type: 'compra' | 'pago' | 'cancelacion'
  title: string
  description: string
  date: string
  tone: 'blue' | 'green' | 'red' | 'amber'
}

function parseDate(value: string) {
  const date = value.replace(' ', 'T')

  return Date.parse(
    /(?:Z|[+-]\d{2}:\d{2})$/i.test(date)
      ? date
      : date + '-05:00',
  )
}

function relativeTime(value: string) {
  const time = parseDate(value)

  if (!Number.isFinite(time)) {
    return 'Fecha no disponible'
  }

  const minutes = Math.max(
    0,
    Math.floor((Date.now() - time) / 60000),
  )

  if (minutes < 1) return 'Hace un momento'
  if (minutes === 1) return 'Hace 1 minuto'
  if (minutes < 60) return `Hace ${minutes} minutos`

  const hours = Math.floor(minutes / 60)

  if (hours === 1) return 'Hace 1 hora'
  if (hours < 24) return `Hace ${hours} horas`

  return new Intl.DateTimeFormat('es-CO', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'America/Bogota',
  }).format(time)
}

function NotificationIcon({
  notification,
}: {
  notification: Notification
}) {
  if (notification.type === 'compra') {
    return <ShoppingCart size={19} />
  }

  if (notification.type === 'cancelacion') {
    return <Ticket size={19} />
  }

  if (notification.tone === 'green') {
    return <CheckCircle size={19} />
  }

  if (notification.tone === 'red') {
    return <CircleAlert size={19} />
  }

  if (notification.tone === 'amber') {
    return <Clock size={19} />
  }

  return <CreditCard size={19} />
}

export function AdminNotifications({
  token,
  account,
}: {
  token: Token
  account?: string
}) {
  const storageKey = account
    ? 'viajaya-notifications-read-' + account
    : null

  const [open, setOpen] = useState(false)

  const [notifications, setNotifications] =
    useState<Notification[]>([])

  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)

  const container = useRef<HTMLDivElement>(null)
  const bell = useRef<HTMLButtonElement>(null)

  const [read, setRead] = useState<string[]>(() => {
    if (!storageKey) return []

    try {
      const value: unknown = JSON.parse(
        localStorage.getItem(storageKey) || '[]',
      )

      return Array.isArray(value)
        ? value.filter(
            (item): item is string =>
              typeof item === 'string',
          )
        : []
    } catch {
      return []
    }
  })

  const unread = notifications.filter(
    (item) => !read.includes(item.id),
  ).length

  /* Guardar notificaciones leídas */

  useEffect(() => {
    if (!storageKey) return

    try {
      localStorage.setItem(
        storageKey,
        JSON.stringify(read.slice(-500)),
      )
    } catch {
      // Si el almacenamiento está bloqueado,
      // las notificaciones siguen funcionando.
    }
  }, [read, storageKey])

  /* Consultar operaciones reales */

  useEffect(() => {
    let active = true
    let running = false

    async function load() {
      if (running) return

      running = true

      setBusy(true)

      try {
        const [compras, pagos, cancelaciones] =
          await Promise.all([
            apiRequest<Compra[]>(
              '/venta/admin/compras?size=30&page=1',
              token,
            ),

            apiRequest<Pago[]>(
              '/venta/admin/pagos?size=30&page=1',
              token,
            ),

            apiRequest<Cancelacion[]>(
              '/venta/admin/cancelaciones?size=30&page=1',
              token,
            ),
          ])

        const result: Notification[] = [
          ...compras.map(
            (compra): Notification => ({
              id: `compra-${compra.id_compra}`,

              type: 'compra',

              title: 'Nueva compra registrada',

              description:
                `Compra #${compra.id_compra} · ` +
                money(Number(compra.total)),

              date: compra.fecha_compra,

              tone: 'blue',
            }),
          ),

          ...pagos.map(
            (pago): Notification => ({
              id:
                `pago-${pago.id_pago}-` +
                pago.estado,

              type: 'pago',

              title:
                pago.estado === 'APROBADO'
                  ? 'Pago aprobado'
                  : pago.estado === 'RECHAZADO'
                    ? 'Pago rechazado'
                    : 'Pago pendiente',

              description:
                `Compra #${pago.id_compra} · ` +
                money(Number(pago.monto)) +
                ` · ${pago.metodo}`,

              date: pago.fecha,

              tone:
                pago.estado === 'APROBADO'
                  ? 'green'
                  : pago.estado === 'RECHAZADO'
                    ? 'red'
                    : 'amber',
            }),
          ),

          ...cancelaciones.map(
            (cancelacion): Notification => ({
              id:
                `cancelacion-` +
                cancelacion.id_cancelacion,

              type: 'cancelacion',

              title: 'Tiquete cancelado',

              description:
                `Tiquete #${cancelacion.id_tiquete} · ` +
                `Reembolso ${money(
                  Number(cancelacion.monto_reembolso),
                )}` +
                ` (${cancelacion.porcentaje_reembolso} %)`,

              date: cancelacion.fecha_cancelacion,

              tone: 'red',
            }),
          ),
        ]

        result.sort(
          (a, b) =>
            (parseDate(b.date) || 0) -
            (parseDate(a.date) || 0),
        )

        if (active) {
          setNotifications(result.slice(0, 30))
          setError('')
        }
      } catch {
        if (active) {
          setError(
            'No se pudieron actualizar las notificaciones.',
          )
        }
      } finally {
        running = false

        if (active) setBusy(false)
      }
    }

    void load()

    const interval = window.setInterval(() => {
      if (!document.hidden) {
        void load()
      }
    }, 30000)

    return () => {
      active = false
      window.clearInterval(interval)
    }
  }, [token, refresh])

  /* Cerrar al hacer clic fuera o presionar Escape */

  useEffect(() => {
    if (!open) return

    function handleOutside(event: MouseEvent) {
      if (
        !container.current?.contains(
          event.target as Node,
        )
      ) {
        setOpen(false)
      }
    }

    function handleEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setOpen(false)
        bell.current?.focus()
      }
    }

    document.addEventListener(
      'mousedown',
      handleOutside,
    )

    document.addEventListener(
      'keydown',
      handleEscape,
    )

    return () => {
      document.removeEventListener(
        'mousedown',
        handleOutside,
      )

      document.removeEventListener(
        'keydown',
        handleEscape,
      )
    }
  }, [open])

  function markRead(id: string) {
    setRead((old) =>
      [...new Set([...old, id])].slice(-500),
    )
  }

  function markAll() {
    setRead((old) =>
      [
        ...new Set([
          ...old,
          ...notifications.map((item) => item.id),
        ]),
      ].slice(-500),
    )
  }

  return (
    <div
      className="admin-notifications"
      ref={container}
    >
      {/* Campana principal */}

      <button
        ref={bell}
        type="button"
        className={
          'notification-bell' +
          (open ? ' is-open' : '')
        }
        aria-label={
          `Notificaciones: ${unread} sin leer`
        }
        aria-expanded={open}
        aria-controls="admin-notification-panel"
        onClick={() => setOpen((old) => !old)}
      >
        <Bell size={22} aria-hidden="true" />

        {unread > 0 && (
          <span className="notification-counter">
            {unread > 99 ? '99+' : unread}
          </span>
        )}
      </button>

      {/* Ventana desplegable */}

      {open && (
        <section
          id="admin-notification-panel"
          className="notification-panel"
          aria-label="Notificaciones recientes"
        >
          <div className="notification-header">
            <div>
              <span className="notification-eyebrow">
                CENTRO DE ACTIVIDAD
              </span>

              <h2>Notificaciones</h2>

              <p>
                {unread > 0
                  ? `${unread} sin leer`
                  : 'Estás al día'}
              </p>
            </div>

            <div className="notification-tools">
              <button
                type="button"
                disabled={busy}
                title="Actualizar"
                aria-label="Actualizar notificaciones"
                onClick={() =>
                  setRefresh((old) => old + 1)
                }
              >
                <RefreshCw
                  size={17}
                  className={busy ? 'is-spinning' : ''}
                />
              </button>

              <button
                type="button"
                title="Cerrar"
                aria-label="Cerrar notificaciones"
                onClick={() => {
                  setOpen(false)
                  bell.current?.focus()
                }}
              >
                <X size={18} />
              </button>
            </div>
          </div>

          <div className="notification-toolbar">
            <span>Actividad reciente</span>

            <button
              type="button"
              onClick={markAll}
              disabled={unread === 0}
            >
              <CheckCheck size={15} />
              Marcar todas como leídas
            </button>
          </div>

          {error && (
            <div
              className="notification-error"
              role="status"
            >
              <CircleAlert size={16} />
              {error}
            </div>
          )}

          <div className="notification-list">
            {busy && notifications.length === 0 && (
              <div
                className="notification-empty"
                role="status"
              >
                <RefreshCw
                  size={27}
                  className="is-spinning"
                />

                <p>Cargando actividad...</p>
              </div>
            )}

            {!busy &&
              !error &&
              notifications.length === 0 && (
                <div className="notification-empty">
                  <Bell size={32} />

                  <strong>No tienes notificaciones</strong>

                  <p>
                    Las nuevas operaciones aparecerán aquí.
                  </p>
                </div>
              )}

            {notifications.map((item) => {
              const isRead = read.includes(item.id)

              return (
                <button
                  key={item.id}
                  type="button"
                  className={
                    'notification-item' +
                    (isRead ? '' : ' unread')
                  }
                  onClick={() => markRead(item.id)}
                >
                  <div
                    className={
                      'notification-icon tone-' +
                      item.tone
                    }
                  >
                    <NotificationIcon
                      notification={item}
                    />
                  </div>

                  <div className="notification-content">
                    <strong>{item.title}</strong>

                    <p>{item.description}</p>

                    <small>
                      {relativeTime(item.date)}
                    </small>
                  </div>

                  {!isRead && (
                    <span
                      className="notification-unread-dot"
                      aria-label="Sin leer"
                    />
                  )}
                </button>
              )
            })}
          </div>

          <div className="notification-footer">
            <span className="notification-live-dot" />

            {error
              ? 'Actualización no disponible'
              : busy
                ? 'Actualizando actividad...'
                : 'Actualización cada 30 segundos'}
          </div>
        </section>
      )}
    </div>
  )
}