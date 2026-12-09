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
  id_ruta: '', id_bus: '', id_conductor: '',
  estado_viaje: '', estado_compra: '', agrupacion: 'dia',
}
type RouteOption = { id_ruta: number; origen: string; destino: string }

export function IndicadoresFiltros({
  token, applied = emptyFilters, onApply, busy = false,
}: {
  token: Token
  applied?: IndicatorFilters
  onApply?: (value: IndicatorFilters) => void
  busy?: boolean
}) {
  const [filters, setFilters] = useState<IndicatorFilters>(applied)
  const [routes, setRoutes] = useState<RouteOption[]>([])
  useEffect(() => setFilters(applied), [applied])
  useEffect(() => {
    let active = true
    apiRequest<RouteOption[]>('/programacion/admin/rutas', token)
      .then(data => { if (active) setRoutes(Array.isArray(data) ? data : []) })
      .catch(() => { if (active) setRoutes([]) })
    return () => { active = false }
  }, [token])

  function update<K extends keyof IndicatorFilters>(key: K, value: IndicatorFilters[K]) {
    setFilters(current => ({ ...current, [key]: value }))
  }
  function reset() {
    setFilters(emptyFilters)
    onApply?.(emptyFilters)
  }

  return (
    <section className="a1-filters dashboard-advanced-filters dashboard-inline-filters" aria-label="Filtros del dashboard">
      <span className="dashboard-filter-label"><Filter size={13} /> FILTROS</span>
      <label>
        <span>Ruta:</span>
        <select aria-label="Ruta" value={filters.id_ruta} disabled={busy} onChange={e => update('id_ruta', e.target.value)}>
          <option value="">Todas las rutas</option>
          {routes.map(route => <option key={route.id_ruta} value={route.id_ruta}>{route.origen} — {route.destino}</option>)}
        </select>
      </label>
      <label>
        <span>Estado:</span>
        <select aria-label="Estado" value={filters.estado_viaje} disabled={busy} onChange={e => update('estado_viaje', e.target.value)}>
          <option value="">Todos los estados</option>
          <option value="PROGRAMADO">Programado</option>
          <option value="EN_CURSO">En curso</option>
          <option value="FINALIZADO">Finalizado</option>
          <option value="CANCELADO">Cancelado</option>
        </select>
      </label>
      <label className="dashboard-filter-unavailable">
        <span>Canal:</span>
        <select aria-label="Canal no disponible en el backend" disabled value="">
          <option value="">Todos los canales</option>
        </select>
      </label>
      <button type="button" className="dashboard-filter-reset" onClick={reset} disabled={busy}>
        <RotateCcw size={13} /> Restablecer
      </button>
      <button type="button" className="dashboard-filter-apply" onClick={() => onApply?.(filters)} disabled={busy}>
        Aplicar
      </button>
    </section>
  )
}
