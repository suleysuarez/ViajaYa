import { useEffect, useState } from 'react'
import { ChevronDown, Filter, RotateCcw } from 'lucide-react'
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
}: {
  token: Token
  applied?: IndicatorFilters
  onApply?: (value: IndicatorFilters) => void
  busy?: boolean
}) {
  const [filters, setFilters] = useState<IndicatorFilters>(applied)
  const [open, setOpen] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [loading, setLoading] = useState(false)
  const [routes, setRoutes] = useState<RouteOption[]>([])
  const [buses, setBuses] = useState<BusOption[]>([])
  const [drivers, setDrivers] = useState<DriverOption[]>([])
  const [loadError, setLoadError] = useState('')

  useEffect(() => {
    setFilters(applied)
  }, [applied])

  useEffect(() => {
    if (!open || loaded || loading) return
    let active = true
    setLoading(true)
    setLoadError('')
    Promise.all([
      apiRequest<RouteOption[]>('/programacion/admin/rutas', token),
      apiRequest<BusOption[]>('/programacion/admin/buses', token),
      apiRequest<DriverOption[]>('/programacion/admin/conductores', token),
    ]).then(([routeOptions, busOptions, driverOptions]) => {
      if (!active) return
      setRoutes(Array.isArray(routeOptions) ? routeOptions : [])
      setBuses(Array.isArray(busOptions) ? busOptions : [])
      setDrivers(Array.isArray(driverOptions) ? driverOptions : [])
      setLoaded(true)
    }).catch(() => {
      if (active) setLoadError('No se pudieron cargar las opciones de filtros.')
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  }, [open, loaded, loading, token])

  function update<K extends keyof IndicatorFilters>(key: K, value: IndicatorFilters[K]) {
    setFilters(current => ({ ...current, [key]: value }))
  }

  function apply() {
    onApply?.(filters)
  }

  function reset() {
    setFilters(emptyFilters)
  }

  return (
    <section className="a1-filters dashboard-advanced-filters">
      <button
        type="button"
        className="dashboard-advanced-toggle"
        aria-expanded={open}
        onClick={() => setOpen(value => !value)}
      >
        <Filter size={14} />
        Filtros avanzados
        <ChevronDown size={14} className={open ? 'is-open' : ''} />
      </button>

      {open && (
        <div className="dashboard-advanced-content">
          <div className="dashboard-advanced-grid">
            <label>
              <span>Ruta</span>
              <select aria-label="Ruta" value={filters.id_ruta} disabled={loading || busy} onChange={e => update('id_ruta', e.target.value)}>
                <option value="">Todas las rutas</option>
                {routes.map(route => <option key={route.id_ruta} value={route.id_ruta}>{route.origen} — {route.destino}</option>)}
              </select>
            </label>
            <label>
              <span>Bus</span>
              <select aria-label="Bus" value={filters.id_bus} disabled={loading || busy} onChange={e => update('id_bus', e.target.value)}>
                <option value="">Todos los buses</option>
                {buses.map(bus => <option key={bus.id_bus} value={bus.id_bus}>{bus.placa}</option>)}
              </select>
            </label>
            <label>
              <span>Conductor</span>
              <select aria-label="Conductor" value={filters.id_conductor} disabled={loading || busy} onChange={e => update('id_conductor', e.target.value)}>
                <option value="">Todos los conductores</option>
                {drivers.map(driver => <option key={driver.id_conductor} value={driver.id_conductor}>{driver.nombre}</option>)}
              </select>
            </label>
            <label>
              <span>Estado del viaje</span>
              <select aria-label="Estado del viaje" value={filters.estado_viaje} disabled={loading || busy} onChange={e => update('estado_viaje', e.target.value)}>
                <option value="">Todos los estados</option>
                <option value="PROGRAMADO">Programado</option>
                <option value="EN_CURSO">En curso</option>
                <option value="FINALIZADO">Finalizado</option>
                <option value="CANCELADO">Cancelado</option>
              </select>
            </label>
            <label>
              <span>Estado de compra</span>
              <select aria-label="Estado de compra" value={filters.estado_compra} disabled={loading || busy} onChange={e => update('estado_compra', e.target.value)}>
                <option value="">Todos los estados</option>
                <option value="PENDIENTE">Pendiente</option>
                <option value="PAGADA">Pagada</option>
                <option value="CANCELADA">Cancelada</option>
                <option value="REEMBOLSADA">Reembolsada</option>
              </select>
            </label>
            <label>
              <span>Agrupar por</span>
              <select aria-label="Agrupar por" value={filters.agrupacion} disabled={busy} onChange={e => update('agrupacion', e.target.value as IndicatorGrouping)}>
                <option value="dia">Día</option>
                <option value="semana">Semana</option>
                <option value="mes">Mes</option>
              </select>
            </label>
          </div>
          {loadError && <small role="alert" className="dashboard-filter-error">{loadError}</small>}
          {loading && <small role="status">Cargando opciones…</small>}
          <div className="dashboard-advanced-actions">
            <button type="button" className="dashboard-filter-reset" onClick={reset} disabled={busy}>
              <RotateCcw size={13} /> Limpiar filtros
            </button>
            <button type="button" className="gestion-primary" onClick={apply} disabled={busy || loading}>
              Aplicar filtros
            </button>
          </div>
        </div>
      )}
    </section>
  )
}
