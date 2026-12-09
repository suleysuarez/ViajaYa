import { IndicadoresSeries } from './IndicadoresSeries'
import { IndicadoresDistribuciones } from './IndicadoresDistribuciones'
import { IndicadoresHistogramas } from './IndicadoresHistogramas'
import { IndicadoresViajes } from './IndicadoresViajes'
import type { AdminIndicators } from '../utils/adminIndicators'
import { IndicadoresPareto } from './IndicadoresPareto'
import { useState } from 'react'
import { IndicadoresFiltros, type IndicatorFilters } from './IndicadoresFiltros'
import { type Token } from '../services/api'
import { IndicadoresAlertas } from './IndicadoresAlertas'
import { IndicadoresGraficas } from './IndicadoresGraficas'
import { IndicadoresEstadisticas } from './IndicadoresEstadisticas'
import { IndicadoresTablas } from './IndicadoresTablas'

import {
  Banknote,
  Ticket,
  Ban,
  Bus,
  Percent,
  Wallet,
  PanelLeftClose,
  PanelLeftOpen,
  CalendarDays,
  RefreshCw,
  Filter,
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
    label?: string
    icon: LucideIcon
  }[]
  tab: string
  changeTab: (name: string) => void
  expanded?: boolean
  onToggle?: () => void
}

const operationItems = ['Rutas', 'Buses', 'Conductores', 'Programación', 'Despachos']
const salesItems = ['Clientes', 'Compras', 'Pagos', 'Tiquetes', 'Cancelaciones']

export function AdminNavigation({ tabs, tab, changeTab, expanded, onToggle }: NavigationProps) {
  const [internalExpanded, setInternalExpanded] = useState(true)
  const pinned = expanded ?? internalExpanded
  const handleToggle = onToggle ?? (() => setInternalExpanded((old) => !old))
  const tabGroups = [
    { title: 'Operación', names: operationItems },
    { title: 'Ventas y clientes', names: salesItems },
  ]

  const renderItem = (item: NavigationProps['tabs'][number]) => {
    const Icon = item.icon
    const active = item.name === tab
    const label = item.label ?? item.name

    return (
      <button
        type="button"
        key={item.name}
        className={active ? 'gestion-rail-item is-active' : 'gestion-rail-item'}
        aria-label={label}
        title={pinned ? undefined : label}
        aria-current={active ? 'page' : undefined}
        aria-pressed={active}
        onClick={() => changeTab(item.name)}
      >
        <Icon size={20} aria-hidden="true" />
        <span>{label}</span>
      </button>
    )
  }

  return (
    <aside className={pinned ? 'gestion-rail-slot is-expanded' : 'gestion-rail-slot'}>
      <nav
        className={pinned ? 'gestion-rail is-pinned' : 'gestion-rail'}
        aria-label="Módulos administrativos"
      >
        {!onToggle && (
          <>
            <div className="gestion-rail-header">
              <span className="gestion-rail-brand-spacer" aria-hidden="true" />
              <button
                type="button"
                className="gestion-rail-toggle"
                aria-label={pinned ? 'Contraer menú' : 'Expandir menú'}
                title={pinned ? 'Contraer menú' : 'Expandir menú'}
                aria-expanded={pinned}
                onClick={handleToggle}
              >
                {pinned ? (
                  <PanelLeftClose size={19} aria-hidden="true" />
                ) : (
                  <PanelLeftOpen size={19} aria-hidden="true" />
                )}
              </button>
            </div>
            <div className="gestion-rail-divider" />
          </>
        )}

        {pinned && (
          <div className="gestion-rail-section-label">
            <span aria-hidden="true" />
            Menú de gestión
          </div>
        )}

        {tabs.filter((item) => item.name === 'Dashboard').map(renderItem)}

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

type Metric = (typeof primary)[number]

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

  const notApplicable = raw == null


  const display =
    notApplicable
      ? (item.key === 'porcentaje_cancelaciones' ? '0 %' : 'No aplica')
      : item.format === 'money'
        ? money(value)
        : item.format === 'percent'
          ? value.toLocaleString('es-CO', {
              maximumFractionDigits: 2,
            }) + ' %'
          : count(value)

  const tone =
    item.key === 'porcentaje_cancelaciones'
      ? (value > 0 ? 'red' : 'neutral')
      : item.tone

  return (
    <article className={'card gestion-kpi tone-' + tone}>
      <div className="dashboard-kpi-top">
        <small>{item.label}</small>
        <div className="gestion-kpi-icon">
          <Icon size={18} aria-hidden="true" />
        </div>
      </div>

      <div className="gestion-kpi-copy">
        <strong>{display}</strong>
        <small className="dashboard-kpi-footnote">
          {item.key === 'ingresos_netos' ? (
            <>
              <span><span>Ventas brutas</span> {money(num(metrics.ventas_brutas))}</span>
              <span className="dashboard-kpi-refund">-{money(num(metrics.reembolsos))} reemb.</span>
            </>
          ) : item.key === 'tiquetes_vendidos' ? (
            <>
              <span>Ticket {money(num(metrics.ticket_promedio))}</span>
              <strong>{num(metrics.conversion_compras).toLocaleString('es-CO', { maximumFractionDigits: 1 })} % conv.</strong>
            </>
          ) : item.key === 'ocupacion_media' ? (
            <>
              <span>{count(metrics.asientos_ocupados)} / {count(metrics.capacidad_total)} as.</span>
              <span>{count(metrics.viajes_proximos)} sal. 24 h</span>
            </>
          ) : (
            <>
              <span>{count(metrics.cancelaciones)} canceladas</span>
              <span>Prom. {money(num(metrics.ingreso_promedio_por_viaje))}</span>
            </>
          )}
        </small>
        {item.key === 'ocupacion_media' && metrics.operacion?.muestra_insuficiente && (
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
  const [canal, setCanal] = useState('')
  const [filtersOpen, setFiltersOpen] = useState(false)
  const today = day()

  /* PERIODOS DISPONIBLES */

  const periods = [
    { label: 'Hoy', start: today },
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
  ]

  const activeFiltersCount = [
    indicatorFilters.id_ruta,
    indicatorFilters.id_bus,
    indicatorFilters.id_conductor,
    indicatorFilters.estado_viaje,
    indicatorFilters.estado_compra,
    canal,
    indicatorFilters.agrupacion !== 'dia' ? indicatorFilters.agrupacion : '',
  ].filter(Boolean).length

  return (
    <>
      <section className="card gestion-period gestion-period-modern dashboard-toolbar dashboard-toolbar--compact">
        <div className="dashboard-toolbar-row">
          <strong className="dashboard-toolbar-label">PERÍODO</strong>
          <div className="gestion-period-switch" role="group" aria-label="Período del dashboard">
            {periods.map((period) => {
              const selected = from === period.start && until === today
              return (
                <button key={period.label} type="button" aria-pressed={selected} onClick={() => {
                  setFrom(period.start)
                  setUntil(today)
                }}>
                  {period.label}
                </button>
              )
            })}
            <span className="dashboard-period-sep" aria-hidden="true" />
            <details className="gestion-custom-period dashboard-custom-period">
              <summary><CalendarDays size={14} /> Personalizar</summary>
              <div className="gestion-custom-fields">
                <label>Desde<input type="date" value={from} max={until} onChange={(e) => e.target.value && e.target.value <= until && setFrom(e.target.value)} /></label>
                <label>Hasta<input type="date" value={until} min={from} onChange={(e) => e.target.value && e.target.value >= from && setUntil(e.target.value)} /></label>
              </div>
            </details>
          </div>
          <div className="dashboard-toolbar-actions">
            <button
              type="button"
              className={filtersOpen ? 'dashboard-icon-btn is-open' : 'dashboard-icon-btn'}
              aria-label="Mostrar u ocultar filtros"
              title="Filtros"
              aria-expanded={filtersOpen}
              onClick={() => setFiltersOpen((open) => !open)}
            >
              <Filter size={16} aria-hidden="true" />
              {activeFiltersCount > 0 && (
                <span className="dashboard-filter-dot" aria-label={`${activeFiltersCount} filtros activos`} />
              )}
            </button>
            <button
              type="button"
              className="dashboard-icon-btn"
              aria-label="Actualizar"
              title="Actualizar"
              disabled={busy}
              onClick={refresh}
            >
              <RefreshCw size={16} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
            </button>
          </div>
        </div>

        <div className={filtersOpen ? 'dashboard-funnel-collapse is-open' : 'dashboard-funnel-collapse gestion-sr-only'}>
          <div className="dashboard-toolbar-divider" />
          <IndicadoresFiltros
            token={token}
            applied={indicatorFilters}
            onApply={(value) => { setIndicatorFilters(value); setFiltersOpen(false) }}
            busy={busy}
            compactDashboard
            canal={canal}
            onCanalChange={setCanal}
          />
        </div>
      </section>

      {metrics && !busy && !error && <DashboardContent metrics={metrics} />}
    </>
  )
}

/* =========================================
   CONTENIDO DEL DASHBOARD
   ========================================= */

function DashboardContent({ metrics }: { metrics: DashboardMetrics }) {
  const rate = num(metrics.ocupacion_porcentaje)
  const total = metrics.capacidad_total
  const occupied = metrics.asientos_ocupados
  const free = Math.max(0, total - occupied)
  const routes = metrics.demanda_por_ruta.map(route => ({
    origen: route.nombre.split(' — ')[0] ?? route.nombre,
    destino: route.nombre.split(' — ')[1] ?? '',
    vendidos: route.vendidos,
    ingresos: Number(route.ingresos_netos),
    acumulado: 0,
  }))
  const rawTrend = metrics.desglose_temporal ?? []
  const trend = rawTrend.slice(-7)
  const trendValues = trend.map(item => num(item.ingresos_netos))
  const peakTrend = Math.max(0, ...trendValues)
  const maxTrend = peakTrend <= 0
    ? 300000
    : peakTrend <= 3000
      ? Math.max(300, Math.ceil(peakTrend / 300) * 300)
      : Math.ceil(peakTrend / 30000) * 30000
  const points = trendValues.map((value, index) => ({
    x: trend.length <= 1 ? 50 : 50 + index * 500 / (trend.length - 1),
    y: 150 - value / maxTrend * 112,
    value,
    label: index === trend.length - 1 ? 'Hoy' : trend[index].periodo,
  }))
  const smoothLine = (() => {
    if (!points.length) return ''
    if (points.length === 1) return `M ${points[0].x},${points[0].y}`
    let d = `M ${points[0].x},${points[0].y}`
    for (let i = 0; i < points.length - 1; i++) {
      const p0 = points[Math.max(0, i - 1)]
      const p1 = points[i]
      const p2 = points[i + 1]
      const p3 = points[Math.min(points.length - 1, i + 2)]
      const cp1x = p1.x + (p2.x - p0.x) / 6
      const cp1y = Math.min(150, Math.max(38, p1.y + (p2.y - p0.y) / 6))
      const cp2x = p2.x - (p3.x - p1.x) / 6
      const cp2y = Math.min(150, Math.max(38, p2.y - (p3.y - p1.y) / 6))
      d += ` C ${cp1x},${cp1y} ${cp2x},${cp2y} ${p2.x},${p2.y}`
    }
    return d
  })()
  const area = points.length
    ? `${smoothLine} L ${points[points.length - 1].x},150 L ${points[0].x},150 Z`
    : ''
  const lastTrendValue = points.length ? points[points.length - 1].value : 0
  const shortMoney = (val: number) =>
    val >= 1000
      ? '$' + Math.round(val / 1000).toLocaleString('es-CO') + 'k'
      : '$' + Math.round(val).toLocaleString('es-CO')
  const yTicks = [0, 1, 2, 3].map(tick => {
    const y = 38 + tick * 37
    const value = maxTrend * (3 - tick) / 3
    const label = value === 0 ? '$0' : shortMoney(value)
    return { tick, y, label }
  })
  const alerts = metrics.alertas ?? []

  return (
    <div className="gestion-dashboard dashboard-reference-layout">
      <div className="gestion-kpi-grid dashboard-kpi-grid">
        {primary.slice(0, 4).map(item => <MetricCard key={item.key} item={item} metrics={metrics} />)}
      </div>

      <div className="gestion-chart-grid dashboard-middle-grid">
        <IndicadoresPareto data={routes} />
        <section className="card gestion-chart dashboard-occupancy-card">
          <div className="gestion-chart-heading">
            <div><h2>Ocupación de buses</h2><p>Asientos con tiquetes activos</p></div>
            <span className="dashboard-alert-count">{count(metrics.baja_ocupacion)} viajes baja ocup.</span>
          </div>
          <div className="gestion-occupancy">
            <div className="gestion-ring" style={{ background: `conic-gradient(#173b5c 0% ${Math.min(100, Math.max(0, rate))}%, #dce8ef ${Math.min(100, Math.max(0, rate))}% 100%)` }}>
              <div><strong>{total > 0 ? rate.toLocaleString('es-CO', { maximumFractionDigits: 2 }) + ' %' : '—'}</strong><small>Ponderada</small></div>
            </div>
            <div className="gestion-ring-legend">
              <span><i className="gestion-dot occupied" />Asientos ocupados<strong>{count(occupied)}</strong></span>
              <span><i className="gestion-dot" />Sin tiquete activo<strong>{count(free)}</strong></span>
              <span className="gestion-capacity">Capacidad total<strong>{count(total)}</strong></span>
            </div>
          </div>
          <div className="dashboard-occupancy-footer">
            <details className="dashboard-trip-details">
              <summary>Ver detalle por viaje <span aria-hidden="true">→</span></summary>
              <IndicadoresViajes data={metrics.ocupacion_por_viaje.map(v => ({ id_viaje: v.id_viaje, capacidad: v.capacidad, ocupadas: v.ocupadas }))} />
            </details>
            <small>Ingreso prom. {money(num(metrics.ingreso_promedio_por_viaje))}</small>
          </div>
        </section>
      </div>

      <div className="dashboard-bottom-grid">
        <section className="card dashboard-trend-card">
          <div className="dashboard-panel-heading">
            <div><h2>Tendencia de ingresos y tiquetes</h2><p>Evolución diaria de los últimos 7 días</p></div>
            <div className="dashboard-legend-group">
              <span className="dashboard-legend"><i /> Ingresos</span>
              {points.length > 0 && (
                <span className="dashboard-legend is-today"><i /> Hoy ({shortMoney(lastTrendValue)})</span>
              )}
            </div>
          </div>
          {points.length ? (
            <svg className="dashboard-trend-svg" viewBox="0 0 580 190" role="img" aria-label="Tendencia de ingresos netos">
              <defs>
                <linearGradient id="dashboardTrendFill" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="0%" stopColor="#7eb8d8" stopOpacity=".48" />
                  <stop offset="100%" stopColor="#7eb8d8" stopOpacity=".04" />
                </linearGradient>
              </defs>
              {yTicks.map(({ tick, y, label }) => (
                <g key={tick}>
                  <line x1="50" x2="550" y1={y} y2={y} stroke="#dce7ef" strokeDasharray="3 4" />
                  <text x="42" y={y + 4} textAnchor="end" fontSize="10" fill="#718398">{label}</text>
                </g>
              ))}
              <path d={area} fill="url(#dashboardTrendFill)" />
              <path d={smoothLine} fill="none" stroke="#183c5d" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
              {points.map((point, index) => {
                const isLast = index === points.length - 1
                return (
                  <g key={index}>
                    <circle
                      cx={point.x}
                      cy={point.y}
                      r={isLast ? 5 : 4}
                      fill={isLast ? '#e4002b' : '#ffffff'}
                      stroke={isLast ? '#ffffff' : '#183c5d'}
                      strokeWidth="2"
                    >
                      <title>{point.label}: {money(point.value)}</title>
                    </circle>
                    {(index === 0 || isLast || index % Math.max(1, Math.ceil(points.length / 6)) === 0) && (
                      <text
                        x={point.x}
                        y="178"
                        textAnchor="middle"
                        fontSize="10"
                        fontWeight={isLast ? '700' : '500'}
                        fill={isLast ? '#e4002b' : '#718398'}
                      >
                        {point.label}
                      </text>
                    )}
                  </g>
                )
              })}
            </svg>
          ) : <div className="gestion-chart-empty">No hay datos de tendencia para este período.</div>}
        </section>

        <section className="card dashboard-alerts-card">
          <div className="dashboard-panel-heading"><h2>Alertas operativas</h2><strong>{alerts.filter(alert => alert.estado !== 'ok').length} activas</strong></div>
          <div className="dashboard-alert-list">
            {alerts.length ? alerts.slice(0, 4).map(alert => (
              <article className={`dashboard-alert-row ${alert.estado}`} key={alert.id}><i aria-hidden="true" /><p><strong>{alert.titulo}</strong> {alert.mensaje}</p></article>
            )) : (
              <>
                <article className="dashboard-alert-row danger"><i /><p><strong>Cancelación:</strong> {count(metrics.cancelaciones)} tiquetes cancelados ({num(metrics.porcentaje_cancelaciones).toLocaleString('es-CO', { maximumFractionDigits: 1 })} %).</p></article>
                <article className="dashboard-alert-row warning"><i /><p><strong>Baja ocupación:</strong> {count(metrics.baja_ocupacion)} viajes por debajo del umbral.</p></article>
                <article className="dashboard-alert-row info"><i /><p><strong>Próximas 24 h:</strong> {count(metrics.viajes_proximos)} salidas programadas.</p></article>
              </>
            )}
          </div>
          <div className="dashboard-alerts-footer">
            <a
              href="#admin-alertas"
              onClick={(e) => {
                e.preventDefault()
                const extra = document.querySelector('.dashboard-extra-details') as HTMLDetailsElement | null
                if (extra) {
                  extra.open = true
                  extra.scrollIntoView({ behavior: 'smooth', block: 'start' })
                }
              }}
            >
              Revisar alertas <span aria-hidden="true">→</span>
            </a>
            <small>Actualizado ahora</small>
          </div>
        </section>
      </div>

      <details className="dashboard-extra-details">
        <summary>Ver análisis detallado y calidad de datos</summary>
        <IndicadoresAlertas metrics={metrics.calidad_datos} />
        <IndicadoresGraficas metrics={{
          tendencia: metrics.desglose_temporal.map(item => ({ periodo: item.periodo, ingresos: Number(item.ingresos_netos), ventas: Number(item.ventas_brutas), reembolsos: Number(item.reembolsos) })),
          demandaHoraria: metrics.demanda_horaria,
          reembolsos: metrics.distribucion_reembolsos,
          pagos: metrics.embudo_pagos,
        }} />
        <IndicadoresEstadisticas metrics={metrics} />
        <IndicadoresSeries metrics={metrics} />
        <IndicadoresDistribuciones metrics={metrics} />
        <IndicadoresHistogramas metrics={metrics} />
        <IndicadoresTablas metrics={metrics} />
      </details>

      <p className="gestion-dashboard-note">Las ventas se filtran por fecha de transacción y la ocupación por fecha de salida. Los asientos sin tiquete activo pueden incluir reservas pendientes.</p>
    </div>
  )
}
