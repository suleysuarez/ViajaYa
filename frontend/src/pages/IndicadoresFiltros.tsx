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
  const [filters, setFilters] = useState(applied)
  const [routes, setRoutes] = useState<RouteOption[]>([])
  const [buses, setBuses] = useState<BusOption[]>([])
  const [loadError, setLoadError] = useState('')

  useEffect(() => {
    setFilters(applied)
  }, [applied])

  useEffect(() => {
    let active = true
    Promise.all([
      apiRequest<RouteOption[]>('/programacion/admin/rutas', token),
      apiRequest<BusOption[]>('/programacion/admin/buses', token),
    ]).then(([routeOptions, busOptions]) => {
      if (!active) return
      setRoutes(routeOptions)
      setBuses(busOptions)
    }).catch(() => {
      if (active) setLoadError('No se pudieron cargar las opciones de filtros.')
    })
    return () => { active = false }
  }, [token])

  function update<K extends keyof IndicatorFilters>(key: K, value: IndicatorFilters[K]) {
    const next = { ...filters, [key]: value }
    setFilters(next)
    onApply?.(next)
  }

  function reset() {
    setFilters(emptyFilters)
    onApply?.(emptyFilters)
  }

  return (
    <div className="a1-filters dashboard-inline-filters">
      <div className="dashboard-filter-label"><Filter size={14} /> FILTROS</div>
      <label>
        <span>Ruta:</span>
        <select value={filters.id_ruta} disabled={busy} onChange={e => update('id_ruta', e.target.value)}>
          <option value="">Todas las rutas</option>
          {routes.map(route => <option key={route.id_ruta} value={route.id_ruta}>{route.origen} — {route.destino}</option>)}
        </select>
      </label>
      <label>
        <span>Estado:</span>
        <select value={filters.estado_viaje} disabled={busy} onChange={e => update('estado_viaje', e.target.value)}>
          <option value="">Todos los estados</option>
          <option value="PROGRAMADO">Programado</option>
          <option value="EN_CURSO">En curso</option>
          <option value="FINALIZADO">Finalizado</option>
          <option value="CANCELADO">Cancelado</option>
        </select>
      </label>
      <label>
        <span>Bus:</span>
        <select value={filters.id_bus} disabled={busy} onChange={e => update('id_bus', e.target.value)}>
          <option value="">Todos los buses</option>
          {buses.map(bus => <option key={bus.id_bus} value={bus.id_bus}>{bus.placa}</option>)}
        </select>
      </label>
      <button type="button" className="dashboard-filter-reset" onClick={reset} disabled={busy}>
        <RotateCcw size={13} /> Restablecer
      </button>
      {loadError && <small className="dashboard-filter-error" role="status">{loadError}</small>}
    </div>
  )
}
