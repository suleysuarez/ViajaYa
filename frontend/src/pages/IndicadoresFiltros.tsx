import { useEffect, useState } from 'react'
import { Filter, RotateCcw } from 'lucide-react'
import type { IndicatorGrouping } from '../utils/adminIndicators'
import { apiRequest, type Token } from '../services/api'

export type IndicatorFilters = {
  id_ruta: string
  id_bus: string
  id_conductor: string
  estado_viaje: string
  estado_compra: string
  agrupacion: IndicatorGrouping
}

const emptyFilters: IndicatorFilters = {
  id_ruta: '',
  id_bus: '',
  id_conductor: '',
  estado_viaje: '',
  estado_compra: '',
  agrupacion: 'dia',
}

type RouteOption = { id_ruta: number; origen: string; destino: string }
type BusOption = { id_bus: number; placa: string }
type DriverOption = { id_conductor: number; nombre: string }

export function IndicadoresFiltros({
  token,
  applied = emptyFilters,
  onApply,
  busy = false,
  compactDashboard = false,
  canal = '',
  onCanalChange,
}: {
  token: Token
  applied?: IndicatorFilters
  onApply?: (value: IndicatorFilters) => void
  busy?: boolean
  compactDashboard?: boolean
  canal?: string
  onCanalChange?: (value: string) => void
}) {
  const [filters, setFilters] = useState<IndicatorFilters>(applied)
  const [routes, setRoutes] = useState<RouteOption[]>([])
  const [buses, setBuses] = useState<BusOption[]>([])
  const [drivers, setDrivers] = useState<DriverOption[]>([])

  useEffect(() => setFilters(applied), [applied])

  useEffect(() => {
    let active = true
    Promise.all([
      apiRequest<RouteOption[]>('/programacion/admin/rutas', token),
      apiRequest<BusOption[]>('/programacion/admin/buses', token),
      apiRequest<DriverOption[]>('/programacion/admin/conductores', token),
    ]).then(([routeData, busData, driverData]) => {
      if (!active) return
      setRoutes(Array.isArray(routeData) ? routeData : [])
      setBuses(Array.isArray(busData) ? busData : [])
      setDrivers(Array.isArray(driverData) ? driverData : [])
    }).catch(() => {
      if (!active) return
      setRoutes([])
      setBuses([])
      setDrivers([])
    })
    return () => { active = false }
  }, [token])

  function update<K extends keyof IndicatorFilters>(key: K, value: IndicatorFilters[K]) {
    const next = { ...filters, [key]: value }
    setFilters(next)
    if (compactDashboard && (key === 'id_ruta' || key === 'estado_viaje')) {
      onApply?.(next)
    }
  }

  function reset() {
    setFilters(emptyFilters)
    onCanalChange?.('')
    onApply?.(emptyFilters)
  }

  if (compactDashboard) {
    return (
      <section className="a1-filters dashboard-advanced-filters dashboard-funnel-panel" aria-label="Filtros del dashboard">
        <div className="dashboard-funnel-grid">
          <label>
            <span>Ruta</span>
            <select aria-label="Ruta" value={filters.id_ruta} disabled={busy} onChange={event => update('id_ruta', event.target.value)}>
              <option value="">Todas las rutas</option>
              {routes.map(route => <option key={route.id_ruta} value={route.id_ruta}>{route.origen} — {route.destino}</option>)}
            </select>
          </label>
          <label>
            <span>Bus</span>
            <select aria-label="Bus" value={filters.id_bus} disabled={busy} onChange={event => update('id_bus', event.target.value)}>
              <option value="">Todos los buses</option>
              {buses.map(bus => <option key={bus.id_bus} value={bus.id_bus}>{bus.placa}</option>)}
            </select>
          </label>
          <label>
            <span>Conductor</span>
            <select aria-label="Conductor" value={filters.id_conductor} disabled={busy} onChange={event => update('id_conductor', event.target.value)}>
              <option value="">Todos los conductores</option>
              {drivers.map(driver => <option key={driver.id_conductor} value={driver.id_conductor}>{driver.nombre}</option>)}
            </select>
          </label>
          <label>
            <span>Estado del viaje</span>
            <select aria-label="Estado del viaje" value={filters.estado_viaje} disabled={busy} onChange={event => update('estado_viaje', event.target.value)}>
              <option value="">Todos los estados</option>
              <option value="PROGRAMADO">Programado</option>
              <option value="EN_CURSO">En curso</option>
              <option value="FINALIZADO">Finalizado</option>
              <option value="CANCELADO">Cancelado</option>
            </select>
          </label>
          <label>
            <span>Estado de compra</span>
            <select aria-label="Estado de compra" value={filters.estado_compra} disabled={busy} onChange={event => update('estado_compra', event.target.value)}>
              <option value="">Todos los estados</option>
              <option value="PAGADA">Pagada</option>
              <option value="PENDIENTE">Pendiente</option>
              <option value="CANCELADA">Cancelada</option>
            </select>
          </label>
          <label>
            <span>Canal</span>
            <select aria-label="Canal" value={canal} disabled={busy} onChange={event => onCanalChange?.(event.target.value)}>
              <option value="">Todos los canales</option>
              <option value="WEB">Web</option>
              <option value="TAQUILLA">Taquilla</option>
            </select>
          </label>
          <label>
            <span>Agrupar por</span>
            <select aria-label="Agrupar por" value={filters.agrupacion} disabled={busy} onChange={event => update('agrupacion', event.target.value as IndicatorGrouping)}>
              <option value="dia">Día</option>
              <option value="semana">Semana</option>
              <option value="mes">Mes</option>
            </select>
          </label>
        </div>

        <div className="dashboard-funnel-actions">
          <button type="button" className="dashboard-filter-reset" onClick={reset} disabled={busy}>
            <RotateCcw size={13} aria-hidden="true" /> Restablecer
          </button>
          <button type="button" className="gestion-primary dashboard-funnel-apply" onClick={() => onApply?.(filters)} disabled={busy}>
            Aplicar filtros
          </button>
        </div>
      </section>
    )
  }

  return (
    <section className="a1-filters dashboard-advanced-filters dashboard-inline-filters" aria-label="Filtros del dashboard">
      <span className="dashboard-filter-label"><Filter size={13} /> FILTROS</span>
      <label>
        <span>Ruta:</span>
        <select aria-label="Ruta" value={filters.id_ruta} disabled={busy} onChange={event => update('id_ruta', event.target.value)}>
          <option value="">Todas las rutas</option>
          {routes.map(route => <option key={route.id_ruta} value={route.id_ruta}>{route.origen} — {route.destino}</option>)}
        </select>
      </label>
      <label>
        <span>Bus:</span>
        <select aria-label="Bus" value={filters.id_bus} disabled={busy} onChange={event => update('id_bus', event.target.value)}>
          <option value="">Todos los buses</option>
          {buses.map(bus => <option key={bus.id_bus} value={bus.id_bus}>{bus.placa}</option>)}
        </select>
      </label>
      <label>
        <span>Conductor:</span>
        <select aria-label="Conductor" value={filters.id_conductor} disabled={busy} onChange={event => update('id_conductor', event.target.value)}>
          <option value="">Todos los conductores</option>
          {drivers.map(driver => <option key={driver.id_conductor} value={driver.id_conductor}>{driver.nombre}</option>)}
        </select>
      </label>
      <label>
        <span>Estado del viaje:</span>
        <select aria-label="Estado del viaje" value={filters.estado_viaje} disabled={busy} onChange={event => update('estado_viaje', event.target.value)}>
          <option value="">Todos los estados</option>
          <option value="PROGRAMADO">Programado</option>
          <option value="EN_CURSO">En curso</option>
          <option value="FINALIZADO">Finalizado</option>
          <option value="CANCELADO">Cancelado</option>
        </select>
      </label>
      <label>
        <span>Estado de compra:</span>
        <select aria-label="Estado de compra" value={filters.estado_compra} disabled={busy} onChange={event => update('estado_compra', event.target.value)}>
          <option value="">Todos los estados</option>
          <option value="PAGADA">Pagada</option>
          <option value="PENDIENTE">Pendiente</option>
          <option value="CANCELADA">Cancelada</option>
        </select>
      </label>
      <label>
        <span>Agrupar por:</span>
        <select aria-label="Agrupar por" value={filters.agrupacion} disabled={busy} onChange={event => update('agrupacion', event.target.value as IndicatorGrouping)}>
          <option value="dia">Día</option>
          <option value="semana">Semana</option>
          <option value="mes">Mes</option>
        </select>
      </label>
      <button type="button" className="dashboard-filter-reset" onClick={reset} disabled={busy}>
        <RotateCcw size={13} /> Limpiar filtros
      </button>
      <button type="button" className="dashboard-filter-apply" onClick={() => onApply?.(filters)} disabled={busy}>
        Aplicar filtros
      </button>
    </section>
  )
}
