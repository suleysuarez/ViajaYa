import { useState } from 'react'

import {
  Banknote,
  Ticket,
  Undo2,
  Ban,
  Bus,
  Clock,
  ChartColumn,
  Percent,
  Wallet,
  PanelLeft,
  CalendarDays,
  RefreshCw,
  type LucideIcon,
} from 'lucide-react'

import { money, day } from '../utils/format'

type MetricRow = Record<string, string | number>

type DashboardMetrics = {
  demanda: {
    origen: string
    destino: string
    vendidos: number
  }[]

  ocupacion_por_viaje: MetricRow[]

  [key: string]: unknown
}

/* =========================================
   MENU LATERAL ADMINISTRATIVO
   ========================================= */

type NavigationProps = {
  tabs: {
    name: string
    icon: LucideIcon
  }[]

  tab: string

  changeTab: (name: string) => void
}

export function AdminNavigation({
  tabs,
  tab,
  changeTab,
}: NavigationProps) {

  const [pinned, setPinned] = useState(false)

  return (
    <aside className="gestion-rail-slot">

      <nav
        className={
          'gestion-rail' +
          (pinned ? ' is-pinned' : '')
        }

        aria-label="Módulos administrativos"
      >

        {/* EXPANDIR O CONTRAER MENU */}

        <button
          type="button"
          className="gestion-rail-pin"

          aria-label={
            pinned
              ? 'Contraer menú'
              : 'Mantener menú desplegado'
          }

          title={
            pinned
              ? 'Contraer menú'
              : 'Expandir menú'
          }

          aria-pressed={pinned}

          onClick={() =>
            setPinned((old) => !old)
          }
        >

          <PanelLeft
            size={21}
            aria-hidden="true"
          />

          <span>Menú de gestión</span>

        </button>

        <div className="gestion-rail-divider" />

        {/* MODULOS ADMINISTRATIVOS */}

        {tabs.map(({ name, icon: Icon }) => (

          <button
            type="button"
            key={name}

            aria-label={name}
            title={name}

            aria-current={
              name === tab
                ? 'page'
                : undefined
            }

            aria-pressed={name === tab}

            onClick={() => changeTab(name)}
          >

            <Icon
              size={21}
              aria-hidden="true"
            />

            <span>{name}</span>

          </button>

        ))}

      </nav>

    </aside>
  )
}

/* =========================================
   INDICADORES PRINCIPALES
   ========================================= */

const primary = [
  {
    key: 'ingresos',
    label: 'Ingresos netos',
    icon: Banknote,
    format: 'money',
    tone: 'blue',
  },
  {
    key: 'vendidos',
    label: 'Tiquetes vendidos',
    icon: Ticket,
    format: 'number',
    tone: 'blue',
  },
  {
    key: 'reembolsos',
    label: 'Reembolsos',
    icon: Undo2,
    format: 'money',
    tone: 'neutral',
  },
  {
    key: 'cancelaciones',
    label: 'Cancelaciones',
    icon: Ban,
    format: 'number',
    tone: 'red',
  },
] as const

/* =========================================
   INDICADORES SECUNDARIOS
   ========================================= */

const secondary = [
  {
    key: 'ocupacion_porcentaje',
    label: 'Ocupación promedio',
    icon: Bus,
    format: 'percent',
    tone: 'blue',
  },
  {
    key: 'viajes_proximos',
    label: 'Salidas próximas 24 h',
    icon: Clock,
    format: 'number',
    tone: 'blue',
  },
  {
    key: 'baja_ocupacion',
    label: 'Viajes con baja ocupación',
    icon: ChartColumn,
    format: 'number',
    tone: 'neutral',
  },
  {
    key: 'porcentaje_cancelaciones',
    label: 'Tasa de cancelación',
    icon: Percent,
    format: 'percent',
    tone: 'red',
  },
  {
    key: 'ingreso_promedio_por_viaje',
    label: 'Ingreso promedio por viaje',
    icon: Wallet,
    format: 'money',
    tone: 'neutral',
  },
] as const

type Metric =
  | (typeof primary)[number]
  | (typeof secondary)[number]

/* =========================================
   FORMATO DE VALORES
   ========================================= */

const num = (value: unknown) => {

  const n = Number(value)

  return Number.isFinite(n) ? n : 0
}

const count = (n: number) =>
  n.toLocaleString('es-CO', {
    maximumFractionDigits: 1,
  })

const formatDate = (value: string) =>
  value.split('-').reverse().join('/')

/* =========================================
   TARJETAS DE INDICADORES
   ========================================= */

function MetricCard({
  item,
  metrics,
}: {
  item: Metric
  metrics: DashboardMetrics
}) {

  const Icon = item.icon

  const value = num(metrics[item.key])

  const display =
    item.format === 'money'
      ? money(value)
      : count(value) +
        (item.format === 'percent' ? ' %' : '')

  return (

    <article
      className={
        'card gestion-kpi tone-' + item.tone
      }
    >

      <div className="gestion-kpi-icon">

        <Icon
          size={21}
          aria-hidden="true"
        />

      </div>

      <div className="gestion-kpi-copy">

        <small>{item.label}</small>

        <strong>{display}</strong>

      </div>

    </article>

  )
}

/* =========================================
   PROPIEDADES DEL DASHBOARD
   ========================================= */

type DashboardProps = {
  metrics: DashboardMetrics | null

  from: string
  until: string

  setFrom: (value: string) => void
  setUntil: (value: string) => void

  busy: boolean
  error: string

  refresh: () => void
}

/* =========================================
   DASHBOARD Y FILTROS DE PERIODOS
   ========================================= */

export function AdminDashboard({
  metrics,
  from,
  until,
  setFrom,
  setUntil,
  busy,
  error,
  refresh,
}: DashboardProps) {

  const today = day()

  /* CALCULAR FECHA DE HACE 12 MESES */

  const yearAgo = new Date(
    today + 'T00:00:00Z',
  )

  const month = yearAgo.getUTCMonth()

  yearAgo.setUTCFullYear(
    yearAgo.getUTCFullYear() - 1,
  )

  // Ajustar el 29 de febrero en años no bisiestos.
  if (yearAgo.getUTCMonth() !== month) {
    yearAgo.setUTCDate(0)
  }

  /* PERIODOS DISPONIBLES */

  const periods = [
    {
      label: '7 días',
      start: day(
        Date.now() - 6 * 86400000,
      ),
    },
    {
      label: '30 días',
      start: day(
        Date.now() - 29 * 86400000,
      ),
    },
    {
      label: '12 meses',
      start: yearAgo
        .toISOString()
        .slice(0, 10),
    },
  ]

  return (
    <>

      {/* =====================================
          SELECTOR DE PERIODOS
          ===================================== */}

      <section className="card gestion-period gestion-period-modern">

        <div className="gestion-period-label">

          <CalendarDays
            size={21}
            aria-hidden="true"
          />

          <div>

            <strong>
              Período de consulta
            </strong>

            <small>
              {formatDate(from)}
              {' — '}
              {formatDate(until)}
            </small>

          </div>

        </div>

        {/* FILTROS RAPIDOS */}

        <div
          className="gestion-period-switch"
          role="group"
          aria-label="Período de indicadores"
        >

          {periods.map((period) => {

            const selected =
              from === period.start &&
              until === today

            return (

              <button
                key={period.label}
                type="button"

                aria-pressed={selected}

                onClick={() => {
                  setFrom(period.start)
                  setUntil(today)
                }}
              >

                {period.label}

              </button>

            )
          })}

        </div>

        {/* BOTON DE ACTUALIZACION */}

        <button
          type="button"

          className="secondary gestion-refresh"

          disabled={busy}

          aria-label="Actualizar indicadores"
          title="Actualizar indicadores"

          onClick={refresh}
        >

          <RefreshCw
            size={17}

            className={
              busy
                ? 'gestion-spinning'
                : ''
            }
          />

        </button>

        {/* =====================================
            PERIODO PERSONALIZADO
            ===================================== */}

        <details className="gestion-custom-period">

          <summary>
            Personalizar período
          </summary>

          <div className="gestion-custom-fields">

            <label>

              Desde

              <input
                type="date"

                value={from}
                max={until}

                onChange={(e) => {

                  if (
                    e.target.value &&
                    e.target.value <= until
                  ) {
                    setFrom(e.target.value)
                  }

                }}
              />

            </label>

            <label>

              Hasta

              <input
                type="date"

                value={until}
                min={from}

                onChange={(e) => {

                  if (
                    e.target.value &&
                    e.target.value >= from
                  ) {
                    setUntil(e.target.value)
                  }

                }}
              />

            </label>

          </div>

        </details>

      </section>

      {/* MOSTRAR INDICADORES REALES */}

      {metrics && !busy && !error && (

        <DashboardContent metrics={metrics} />

      )}

    </>
  )
}

/* =========================================
   CONTENIDO DEL DASHBOARD
   ========================================= */

function DashboardContent({
  metrics,
}: {
  metrics: DashboardMetrics
}) {

  /* ORDENAR DEMANDA POR RUTA */

  const routes = [...metrics.demanda].sort(
    (a, b) =>
      num(b.vendidos) - num(a.vendidos),
  )

  const max = Math.max(
    1,
    ...routes.map((r) => num(r.vendidos)),
  )

  /* CALCULAR OCUPACION REAL */

  const total =
    metrics.ocupacion_por_viaje.reduce(
      (sum, v) => sum + num(v.capacidad),
      0,
    )

  const occupied =
    metrics.ocupacion_por_viaje.reduce(
      (sum, v) => sum + num(v.ocupadas),
      0,
    )

  const rate =
    total > 0

      ? Math.min(
          100,
          Math.max(
            0,
            (occupied / total) * 100,
          ),
        )

      : 0

  const free = Math.max(
    0,
    total - occupied,
  )

  return (

    <div className="gestion-dashboard">

      {/* =====================================
          INDICADORES PRINCIPALES
          ===================================== */}

      <div className="gestion-kpi-grid">

        {primary.map((item) => (

          <MetricCard
            key={item.key}
            item={item}
            metrics={metrics}
          />

        ))}

      </div>

      {/* =====================================
          GRAFICOS DEL DASHBOARD
          ===================================== */}

      <div className="gestion-chart-grid">

        {/* DEMANDA POR RUTA */}

        <section className="card gestion-chart">

          <div className="gestion-chart-heading">

            <div>

              <h2>Demanda por ruta</h2>

              <p>
                Tiquetes vendidos durante el período
              </p>

            </div>

            <ChartColumn
              size={23}
              aria-hidden="true"
            />

          </div>

          {routes.length === 0 ? (

            <div className="gestion-chart-empty">

              <Ticket size={32} />

              <p>
                No hay ventas en este período.
              </p>

            </div>

          ) : (

            <div className="gestion-route-list">

              {routes.map((route, index) => (

                <div
                  className="gestion-route-row"

                  key={
                    route.origen +
                    '|' +
                    route.destino
                  }
                >

                  <div className="gestion-route-label">

                    <span>

                      <small>

                        {String(index + 1).padStart(
                          2,
                          '0',
                        )}

                      </small>

                      {route.origen}
                      {' → '}
                      {route.destino}

                    </span>

                    <strong>

                      {count(num(route.vendidos))}

                    </strong>

                  </div>

                  {/* BARRA DE DEMANDA */}

                  <div
                    className="gestion-route-track"
                    aria-hidden="true"
                  >

                    <div
                      style={{
                        width: `${
                          (
                            Math.max(
                              0,
                              num(route.vendidos),
                            ) / max
                          ) * 100
                        }%`,
                      }}
                    />

                  </div>

                </div>

              ))}

            </div>

          )}

        </section>

        {/* =====================================
            OCUPACION DE BUSES
            ===================================== */}

        <section className="card gestion-chart">

          <div className="gestion-chart-heading">

            <div>

              <h2>Ocupación de buses</h2>

              <p>
                Asientos con tiquetes activos
              </p>

            </div>

            <Bus
              size={23}
              aria-hidden="true"
            />

          </div>

          <div className="gestion-occupancy">

            {/* GRAFICO CIRCULAR */}

            <div
              className="gestion-ring"

              style={{
                background: `conic-gradient(
                  #4d8eb5 0% ${rate}%,
                  #dce8ef ${rate}% 100%
                )`,
              }}
            >

              <div>

                <strong>

                  {total
                    ? count(rate) + ' %'
                    : '—'}

                </strong>

                <small>

                  {total
                    ? 'Ocupación'
                    : 'Sin viajes'}

                </small>

              </div>

            </div>

            {/* LEYENDA DE OCUPACION */}

            <div className="gestion-ring-legend">

              <span>

                <i className="gestion-dot occupied" />

                Asientos ocupados

                <strong>
                  {count(occupied)}
                </strong>

              </span>

              <span>

                <i className="gestion-dot" />

                Sin tiquete activo

                <strong>
                  {count(free)}
                </strong>

              </span>

              <span className="gestion-capacity">

                Capacidad total

                <strong>
                  {count(total)}
                </strong>

              </span>

            </div>

          </div>

          {!total && (

            <p className="gestion-chart-note">

              Amplía el período para consultar
              la ocupación de otros viajes.

            </p>

          )}

        </section>

      </div>

      {/* =====================================
          INDICADORES SECUNDARIOS
          ===================================== */}

      <div className="gestion-kpi-grid gestion-kpi-secondary">

        {secondary.map((item) => (

          <MetricCard
            key={item.key}
            item={item}
            metrics={metrics}
          />

        ))}

      </div>

      {/* INFORMACION SOBRE LOS INDICADORES */}

      <p className="gestion-dashboard-note">

        Las ventas se filtran por fecha de transacción
        y la ocupación por fecha de salida.
        Los asientos sin tiquete activo pueden incluir
        reservas pendientes.

      </p>

    </div>

  )
}