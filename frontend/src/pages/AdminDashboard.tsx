import { IndicadoresSeries } from './IndicadoresSeries'
import { IndicadoresDistribuciones } from './IndicadoresDistribuciones'
import { IndicadoresHistogramas } from './IndicadoresHistogramas'
import { IndicadoresViajes } from './IndicadoresViajes'
import type { AdminIndicators } from '../utils/adminIndicators'
import { IndicadoresPareto } from './IndicadoresPareto'
import { useState } from 'react'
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
  Ban,
  Bus,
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
const salesItems = ['Clientes', 'Compras', 'Pagos', 'Tiquetes', 'Cancelaciones']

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
          <span className="gestion-rail-brand-spacer" aria-hidden="true" />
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
        <small className="dashboard-kpi-footnote">
          {item.key === 'ingresos_netos'
            ? <><span>Ventas brutas</span>{`: ${money(num(metrics.ventas_brutas))} · ${money(num(metrics.reembolsos))} reemb.`}</>
            : item.key === 'tiquetes_vendidos'
              ? `Ticket ${money(num(metrics.ticket_promedio))} · ${num(metrics.conversion_compras).toLocaleString('es-CO', { maximumFractionDigits: 1 })} % conv.`
              : item.key === 'ocupacion_media'
                ? `${count(metrics.asientos_ocupados)} / ${count(metrics.capacidad_total)} as. · ${count(metrics.viajes_proximos)} sal. 24 h`
                : `${count(metrics.cancelaciones)} canceladas · Prom. ${money(num(metrics.ingreso_promedio_por_viaje))}`}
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
    {
      label: '12 meses',
      start: yearAgo
        .toISOString()
        .slice(0, 10),
    },
  ]

  return (
    <>
      <section className="card gestion-period gestion-period-modern dashboard-toolbar">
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
            <details className="gestion-custom-period dashboard-custom-period">
              <summary><CalendarDays size={14} /> Personalizar</summary>
              <div className="gestion-custom-fields">
                <label>Desde<input type="date" value={from} max={until} onChange={(e) => e.target.value && e.target.value <= until && setFrom(e.target.value)} /></label>
                <label>Hasta<input type="date" value={until} min={from} onChange={(e) => e.target.value && e.target.value >= from && setUntil(e.target.value)} /></label>
              </div>
            </details>
          </div>
          <button type="button" className="secondary gestion-refresh" disabled={busy} onClick={refresh}>
            <RefreshCw size={15} className={busy ? 'gestion-spinning' : ''} />
            Actualizar
          </button>
        </div>
        <div className="dashboard-toolbar-divider" />
        <IndicadoresFiltros token={token} applied={indicatorFilters} onApply={setIndicatorFilters} busy={busy} />
      </section>

      {exportError && <p role="alert">{exportError}</p>}
      {metrics && !busy && !error && <DashboardContent metrics={metrics} />}
      <details className="dashboard-export-details">
        <summary>Exportar informe</summary>
        <div>
          <button type="button" className="gestion-secondary" disabled={busy || !!exporting || !metrics || !!error} onClick={() => void exportIndicators('xlsx')}>
            <Download size={15} /> {exporting === 'xlsx' ? 'Generando...' : 'Exportar Excel'}
          </button>
          <button type="button" className="gestion-secondary" disabled={busy || !!exporting || !metrics || !!error} onClick={() => void exportIndicators('pdf')}>
            <Download size={15} /> {exporting === 'pdf' ? 'Generando...' : 'Exportar PDF'}
          </button>
        </div>
      </details>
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
  const trend = metrics.desglose_temporal ?? []
  const trendValues = trend.map(item => num(item.ingresos_netos))
  const maxTrend = Math.max(150000, Math.ceil(Math.max(0, ...trendValues) / 50000) * 50000)
  const points = trendValues.map((value, index) => ({
    x: trend.length <= 1 ? 50 : 50 + index * 500 / (trend.length - 1),
    y: 150 - value / maxTrend * 112,
    value,
    label: trend[index].periodo,
  }))
  const line = points.map(point => `${point.x},${point.y}`).join(' ')
  const area = points.length
    ? `M ${points[0].x},150 L ${points.map(point => `${point.x},${point.y}`).join(' L ')} L ${points[points.length - 1].x},150 Z`
    : ''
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
            <div><h2>Tendencia de ingresos y tiquetes</h2><p>Evolución diaria del período seleccionado</p></div>
            <span className="dashboard-legend"><i /> Ingresos</span>
          </div>
          {points.length ? (
            <svg className="dashboard-trend-svg" viewBox="0 0 580 190" role="img" aria-label="Tendencia de ingresos netos">
              <defs><linearGradient id="dashboardTrendFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#7eb8d8" stopOpacity=".48" /><stop offset="100%" stopColor="#7eb8d8" stopOpacity=".04" /></linearGradient></defs>
              {[0,1,2,3].map(tick => {
                const y = 38 + tick * 37
                const value = maxTrend * (3 - tick) / 3
                const label = value === 0 ? '$0' : '$' + Math.round(value / 1000).toLocaleString('es-CO') + 'k'
                return (
                  <g key={tick}>
                    <line x1="50" x2="550" y1={y} y2={y} stroke="#dce7ef" strokeDasharray="3 4" />
                    <text x="42" y={y + 4} textAnchor="end" fontSize="10" fill="#718398">{label}</text>
                  </g>
                )
              })}
              <path d={area} fill="url(#dashboardTrendFill)" />
              <polyline points={line} fill="none" stroke="#183c5d" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
              {points.map((point,index) => <g key={index}>
                <circle cx={point.x} cy={point.y} r="4" fill="#fff" stroke="#183c5d" strokeWidth="2"><title>{point.label}: {money(point.value)}</title></circle>
                {(index === 0 || index === points.length - 1 || index % Math.max(1, Math.ceil(points.length / 6)) === 0) && <text x={point.x} y="178" textAnchor="middle" fontSize="10" fill="#718398">{point.label}</text>}
              </g>)}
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

 + (value / 1000).toLocaleString('es-CO', { maximumFractionDigits: 0 }) + 'k'}</text></g>
              })}
              <path d={area} fill="url(#dashboardTrendFill)" />
              <polyline points={line} fill="none" stroke="#183c5d" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
              {points.map((point,index) => <g key={index}>
                <circle cx={point.x} cy={point.y} r="4" fill="#fff" stroke="#183c5d" strokeWidth="2"><title>{point.label}: {money(point.value)}</title></circle>
                {(index === 0 || index === points.length - 1 || index % Math.max(1, Math.ceil(points.length / 6)) === 0) && <text x={point.x} y="178" textAnchor="middle" fontSize="10" fill="#718398">{point.label}</text>}
              </g>)}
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

 + Math.round(value / 1000).toLocaleString('es-CO') + 'k'
                return (
                  <g key={tick}>
                    <line x1="50" x2="550" y1={y} y2={y} stroke="#dce7ef" strokeDasharray="3 4" />
                    <text x="42" y={y + 4} textAnchor="end" fontSize="10" fill="#718398">{label}</text>
                  </g>
                )
              })}
              <path d={area} fill="url(#dashboardTrendFill)" />
              <polyline points={line} fill="none" stroke="#183c5d" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
              {points.map((point,index) => <g key={index}>
                <circle cx={point.x} cy={point.y} r="4" fill="#fff" stroke="#183c5d" strokeWidth="2"><title>{point.label}: {money(point.value)}</title></circle>
                {(index === 0 || index === points.length - 1 || index % Math.max(1, Math.ceil(points.length / 6)) === 0) && <text x={point.x} y="178" textAnchor="middle" fontSize="10" fill="#718398">{point.label}</text>}
              </g>)}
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

 + (value / 1000).toLocaleString('es-CO', { maximumFractionDigits: 0 }) + 'k'}</text></g>
              })}
              <path d={area} fill="url(#dashboardTrendFill)" />
              <polyline points={line} fill="none" stroke="#183c5d" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
              {points.map((point,index) => <g key={index}>
                <circle cx={point.x} cy={point.y} r="4" fill="#fff" stroke="#183c5d" strokeWidth="2"><title>{point.label}: {money(point.value)}</title></circle>
                {(index === 0 || index === points.length - 1 || index % Math.max(1, Math.ceil(points.length / 6)) === 0) && <text x={point.x} y="178" textAnchor="middle" fontSize="10" fill="#718398">{point.label}</text>}
              </g>)}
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

