import { IndicadoresSeries } from './IndicadoresSeries'
import { IndicadoresDistribuciones } from './IndicadoresDistribuciones'
import { IndicadoresHistogramas } from './IndicadoresHistogramas'
import { IndicadoresViajes } from './IndicadoresViajes'
import type { AdminIndicators } from '../utils/adminIndicators'
import { IndicadoresPareto } from './IndicadoresPareto'
import { useState } from 'react'
import viajaYaLogo from '../assets/images/viajaya-logo-400.webp'
import { IndicadoresFiltros, type IndicatorFilters } from './IndicadoresFiltros'
import { apiBase, type Token } from '../services/api'
import { indicatorsPath } from '../utils/adminIndicators'
import { Download } from 'lucide-react'
import { IndicadoresAlertas } from './IndicadoresAlertas'
import { IndicadoresGraficas } from './IndicadoresGraficas'
import { IndicadoresEstadisticas } from './IndicadoresEstadisticas'
import { IndicadoresTablas } from './IndicadoresTablas'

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
  PanelLeftClose,
  PanelLeftOpen,
  CalendarDays,
  RefreshCw,
  type LucideIcon,
} from 'lucide-react'

import { money, day } from '../utils/format'

type DashboardMetrics = AdminIndicators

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

const operationItems = ['Rutas', 'Buses', 'Conductores', 'Programación', 'Despachos']
const salesItems = ['Clientes', 'Compras', 'Pagos', 'Tiquetes', 'Cancelaciones', 'Reportes']

export function AdminNavigation({ tabs, tab, changeTab }: NavigationProps) {
  const [pinned, setPinned] = useState(false)
  const tabGroups = [
    { title: 'Operación', names: operationItems },
    { title: 'Ventas y clientes', names: salesItems },
  ]

  const renderItem = (item: NavigationProps['tabs'][number]) => {
    const Icon = item.icon
    const active = item.name === tab

    return (
      <button
        type="button"
        key={item.name}
        className={active ? 'gestion-rail-item is-active' : 'gestion-rail-item'}
        aria-label={item.name}
        title={pinned ? undefined : item.name}
        aria-current={active ? 'page' : undefined}
        aria-pressed={active}
        onClick={() => changeTab(item.name)}
      >
        <Icon size={20} aria-hidden="true" />
        <span>{item.name}</span>
      </button>
    )
  }

  return (
    <aside className={pinned ? 'gestion-rail-slot is-expanded' : 'gestion-rail-slot'}>
      <nav
        className={pinned ? 'gestion-rail is-pinned' : 'gestion-rail'}
        aria-label="Módulos administrativos"
      >
        <div className="gestion-rail-header">
          {pinned ? (
            <img
              className="gestion-rail-logo"
              src={viajaYaLogo}
              alt="ViajaYa"
            />
          ) : (
            <img
              className="gestion-rail-logo is-compact"
              src="/src/assets/images/viajaya-logo-400.webp"
              alt="ViajaYa"
            />
          )}
          <button
            type="button"
            className="gestion-rail-toggle"
            aria-label={pinned ? 'Contraer menú' : 'Expandir menú'}
            title={pinned ? 'Contraer menú' : 'Expandir menú'}
            aria-expanded={pinned}
            onClick={() => setPinned((old) => !old)}
          >
            {pinned ? (
              <PanelLeftClose size={19} aria-hidden="true" />
            ) : (
              <PanelLeftOpen size={19} aria-hidden="true" />
            )}
          </button>
        </div>

        <div className="gestion-rail-divider" />

        {pinned && (
          <div className="gestion-rail-section-label">
            <span aria-hidden="true" />
            Menú de gestión
          </div>
        )}

        {tabs.filter((item) => item.name === 'Indicadores').map(renderItem)}

        {tabGroups.map((group) => (
          <div className="gestion-rail-group" key={group.title}>
            {pinned ? (
              <h2 className="gestion-rail-group-title">{group.title}</h2>
            ) : (
              <div className="gestion-rail-group-divider" aria-hidden="true" />
            )}
            {tabs.filter((item) => group.names.includes(item.name)).map(renderItem)}
          </div>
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
    key: 'ingresos_netos',
    label: 'Ingresos netos',
    icon: Banknote,
    format: 'money',
    tone: 'blue',
  },
  {
    key: 'tiquetes_vendidos',
    label: 'Tiquetes vendidos',
    icon: Ticket,
    format: 'number',
    tone: 'blue',
  },
  {
    key: 'ocupacion_media',
    label: 'Ocupaci\u00f3n promedio',
    icon: Bus,
    format: 'percent',
    tone: 'blue',
  },
  {
    key: 'porcentaje_cancelaciones',
    label: 'Tasa de cancelaci\u00f3n',
    icon: Ban,
    format: 'percent',
    tone: 'red',
  },
  {
    key: 'conversion_compras',
    label: 'Conversi\u00f3n de compras',
    icon: Percent,
    format: 'percent',
    tone: 'blue',
  },
  {
    key: 'ticket_promedio',
    label: 'Ticket promedio',
    icon: Wallet,
    format: 'money',
    tone: 'neutral',
  },
] as const

/* =========================================
   INDICADORES SECUNDARIOS
   ========================================= */

const secondary = [
  {
    key: 'ventas_brutas',
    label: 'Ventas brutas',
    icon: Banknote,
    format: 'money',
    tone: 'neutral',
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
  {
    key: 'ocupacion_porcentaje',
    label: 'Ocupación ponderada',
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

  const raw = item.key === 'ocupacion_media'
    ? metrics.operacion?.ocupacion_media
    : metrics[item.key]

  const value = num(raw)

  const notApplicable =
    raw == null ||
    (item.key === 'porcentaje_cancelaciones' &&
      metrics.tiquetes_vendidos === 0) ||
    (item.key === 'conversion_compras' &&
      metrics.compras_creadas === 0) ||
    (item.key === 'ocupacion_porcentaje' &&
      metrics.capacidad_total === 0)

  const display =
    notApplicable
      ? 'No aplica'
      : item.format === 'money'
        ? money(value)
        : item.format === 'percent'
          ? value.toLocaleString('es-CO', {
              maximumFractionDigits: 2,
            }) + ' %'
          : count(value)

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
        {item.key === 'ocupacion_media' &&
          metrics.operacion?.muestra_insuficiente && (
            <small>Muestra insuficiente</small>
        )}

      </div>

    </article>

  )
}

/* =========================================
   PROPIEDADES DEL DASHBOARD
   ========================================= */

type DashboardProps = {
  token: Token
  metrics: DashboardMetrics | null

  from: string
  until: string

  setFrom: (value: string) => void
  setUntil: (value: string) => void
  indicatorFilters: IndicatorFilters
  setIndicatorFilters: (value: IndicatorFilters) => void

  busy: boolean
  error: string

  refresh: () => void
}

/* =========================================
   DASHBOARD Y FILTROS DE PERIODOS
   ========================================= */

export function AdminDashboard({
  token,
  metrics,
  from,
  until,
  setFrom,
  setUntil,
  indicatorFilters,
  setIndicatorFilters,
  busy,
  error,
  refresh,
}: DashboardProps) {

  const [section, setSection] = useState<
    'resumen' | 'analisis' | 'alertas'
  >('resumen')

  const [exporting, setExporting] = useState('')
  const [exportError, setExportError] = useState('')

  async function exportIndicators(format: 'pdf' | 'xlsx') {
    if (exporting || busy || !metrics || error) return

    setExporting(format)
    setExportError('')

    try {
      const jwt = await token()

      if (!jwt) throw new Error('Inicia sesion nuevamente.')
      if (!apiBase) throw new Error('Backend no configurado.')

      const path = indicatorsPath({
        desde: from,
        hasta: until,
        ...indicatorFilters,
      }).replace(
        '/indicadores?',
        '/indicadores/exportar?',
      )

      const response = await fetch(
        apiBase + path + '&formato=' + format,
        {
          headers: { Authorization: 'Bearer ' + jwt },
          cache: 'no-store',
        },
      )

      if (!response.ok) {
        throw new Error('No se pudo generar el informe.')
      }

      const expected = format === 'pdf'
        ? 'application/pdf'
        : 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

      if (!response.headers.get('Content-Type')?.includes(expected)) {
        throw new Error('El servidor no devolvio un archivo valido.')
      }

      const url = URL.createObjectURL(await response.blob())
      const link = document.createElement('a')

      link.href = url
      link.download =
        'ViajaYa-Indicadores-' + from + '-' + until + '.' + format

      document.body.appendChild(link)
      link.click()
      link.remove()

      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (e) {
      setExportError(
        e instanceof Error ? e.message : 'Error de exportacion.'
      )
    } finally {
      setExporting('')
    }
  }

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

      <IndicadoresFiltros
        token={token}
        applied={indicatorFilters}
        onApply={setIndicatorFilters}
        busy={busy}
      />

      <div className="a1-export-actions">
        <button
          type="button"
          className="gestion-secondary"
          disabled={busy || !!exporting || !metrics || !!error}
          onClick={() => void exportIndicators('xlsx')}
        >
          <Download size={17} />
          {exporting === 'xlsx' ? 'Generando...' : 'Exportar Excel'}
        </button>

        <button
          type="button"
          className="gestion-secondary"
          disabled={busy || !!exporting || !metrics || !!error}
          onClick={() => void exportIndicators('pdf')}
        >
          <Download size={17} />
          {exporting === 'pdf' ? 'Generando...' : 'Exportar PDF'}
        </button>

        {exportError && <p role="alert">{exportError}</p>}
      </div>

      {/* MOSTRAR INDICADORES REALES */}

      {metrics && !busy && !error && (

        <>
          <nav
            className="card indicadores-tabs"
            aria-label="Secciones de indicadores"
          >
            {([
              ['resumen', 'Resumen'],
              ['analisis', 'An\u00e1lisis'],
              ['alertas', 'Alertas'],
            ] as const).map(([value, label]) => (
              <button
                key={value}
                type="button"
                aria-pressed={section === value}
                onClick={() => setSection(value)}
              >
                {label}
              </button>
            ))}
          </nav>

          {section === 'resumen' && (
            <DashboardContent metrics={metrics} />
          )}

          {section === 'analisis' && (
            <>
            <IndicadoresGraficas
              metrics={{
                tendencia: metrics.desglose_temporal.map(item => ({
                  periodo: item.periodo,
                  ingresos: Number(item.ingresos_netos),
                  ventas: Number(item.ventas_brutas),
                  reembolsos: Number(item.reembolsos),
                })),
                demandaHoraria: metrics.demanda_horaria,
                reembolsos: metrics.distribucion_reembolsos,
                pagos: metrics.embudo_pagos,
              }}
            />
            <IndicadoresEstadisticas metrics={metrics} />
            <IndicadoresSeries metrics={metrics} />
            <IndicadoresDistribuciones metrics={metrics} />
            <IndicadoresHistogramas metrics={metrics} />
            <IndicadoresTablas metrics={metrics} />
            </>
          )}

          {section === 'alertas' && (
            <IndicadoresAlertas metrics={metrics.calidad_datos} />
          )}
        </>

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


  const rate = num(metrics.ocupacion_porcentaje)

  const total = metrics.capacidad_total
  const occupied = metrics.asientos_ocupados
  const free = Math.max(0, total - occupied)

  const routes = metrics.pareto_rutas.map(route => ({
    origen: route.origen,
    destino: route.destino,
    vendidos: route.vendidos,
    acumulado: Number(route.acumulado),
  }))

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

        <IndicadoresPareto data={routes} />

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
            <div
              className="gestion-ring"
              style={{
                background: `conic-gradient(
                  #4d8eb5 0% ${Math.min(100, Math.max(0, rate))}%,
                  #dce8ef ${Math.min(100, Math.max(0, rate))}% 100%
                )`,
              }}
            >
              <div>
                <strong>{total > 0
                  ? rate.toLocaleString('es-CO', {
                      maximumFractionDigits: 2,
                    }) + ' %'
                  : '\u2014'}
                </strong>
                <small>Ocupaci&oacute;n ponderada</small>
              </div>
            </div>

            <div className="gestion-ring-legend">
              <span>
                <i className="gestion-dot occupied" />
                Asientos ocupados
                <strong>{count(occupied)}</strong>
              </span>

              <span>
                <i className="gestion-dot" />
                Sin tiquete activo
                <strong>{count(free)}</strong>
              </span>

              <span className="gestion-capacity">
                Capacidad total
                <strong>{count(total)}</strong>
              </span>
            </div>
          </div>

          <IndicadoresViajes
            data={metrics.ocupacion_por_viaje.map(v => ({
              id_viaje: v.id_viaje,
              capacidad: v.capacidad,
              ocupadas: v.ocupadas,
            }))}
          />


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