import { useEffect, useState } from 'react'
import { SlidersHorizontal } from 'lucide-react'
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

type RouteOption = {
  id_ruta: number
  origen: string
  destino: string
}

type BusOption = {
  id_bus: number
  placa: string
}

type DriverOption = {
  id_conductor: number
  nombre: string
}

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
  const [open, setOpen] = useState(false)
  const [filters, setFilters] = useState(applied)

  const [routes, setRoutes] = useState<RouteOption[]>([])
  const [buses, setBuses] = useState<BusOption[]>([])
  const [drivers, setDrivers] = useState<DriverOption[]>([])

  const [loaded, setLoaded] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!open || loaded) return

    let active = true

    setLoading(true)
    setError('')

    Promise.all([
      apiRequest<RouteOption[]>('/programacion/admin/rutas', token),
      apiRequest<BusOption[]>('/programacion/admin/buses', token),
      apiRequest<DriverOption[]>('/programacion/admin/conductores', token),
    ]).then(([r, b, d]) => {
      if (!active) return

      setRoutes(r)
      setBuses(b)
      setDrivers(d)
      setLoading(false)
      setLoaded(true)
    }).catch(() => {
      if (active) {
        setError('No se pudieron cargar los filtros. Cierra y vuelve a abrir el panel.')
      }
    }).finally(() => {
      if (active) setLoading(false)
    })

    return () => { active = false }
  }, [open, loaded, token])

  function update<K extends keyof IndicatorFilters>(key: K, value: IndicatorFilters[K]) {
    setFilters(previous => ({
      ...previous,
      [key]: value,
    }))
  }

  return (
    <section className="card a1-filters">
      <button
        type="button"
        className="a1-filter-toggle"
        aria-expanded={open}
        aria-controls="a1-filter-fields"
        onClick={() => setOpen(!open)}
      >
        <SlidersHorizontal size={19} />
        Filtros avanzados
        <span>{open ? '\u2212' : '+'}</span>
      </button>

      {open && (
        <div id="a1-filter-fields">
          {loading && <p role="status">Cargando filtros...</p>}
          {error && <p role="alert">{error}</p>}

          <div className="a1-filter-grid">
            <label>
              Ruta
              <select
                value={filters.id_ruta}
                disabled={loading || !loaded || busy}
                onChange={e => update('id_ruta', e.target.value)}
              >
                <option value="">Todas las rutas</option>
                {routes.map(r => (
                  <option key={r.id_ruta} value={r.id_ruta}>
                    {r.origen} - {r.destino}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Bus
              <select
                value={filters.id_bus}
                disabled={loading || !loaded || busy}
                onChange={e => update('id_bus', e.target.value)}
              >
                <option value="">Todos los buses</option>
                {buses.map(b => (
                  <option key={b.id_bus} value={b.id_bus}>
                    {b.placa}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Conductor
              <select
                value={filters.id_conductor}
                disabled={loading || !loaded || busy}
                onChange={e => update('id_conductor', e.target.value)}
              >
                <option value="">Todos los conductores</option>
                {drivers.map(d => (
                  <option key={d.id_conductor} value={d.id_conductor}>
                    {d.nombre}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Estado del viaje
              <select
                disabled
                value={filters.estado_viaje}
                onChange={e => update('estado_viaje', e.target.value)}
              >
                <option value="">Todos los estados</option>
                <option value="PROGRAMADO">Programado</option>
                <option value="EN_CURSO">En curso</option>
                <option value="FINALIZADO">Finalizado</option>
                <option value="CANCELADO">Cancelado</option>
              </select>
            </label>

            <label>
              Estado de compra
              <select
                disabled
                value={filters.estado_compra}
                onChange={e => update('estado_compra', e.target.value)}
              >
                <option value="">Todas las compras</option>
                <option value="PENDIENTE">Pendiente</option>
                <option value="PAGADA">Pagada</option>
                <option value="CANCELADA">Cancelada</option>
                <option value="EXPIRADA">Expirada</option>
                <option value="RECHAZADA">Rechazada</option>
              </select>
            </label>

            <label>
              Agrupar por
              <select
                value={filters.agrupacion}
                onChange={e => update('agrupacion', e.target.value as IndicatorGrouping)}
              >
                <option value="dia">D&iacute;a</option>
                <option value="semana">Semana</option>
                <option value="mes">Mes</option>
              </select>
            </label>
          </div>

          <div className="a1-filter-actions">
            <button
              type="button"
              className="gestion-secondary"
              disabled={busy}
              onClick={() => {
                setFilters(emptyFilters)
                onApply?.(emptyFilters)
              }}
            >
              Limpiar filtros
            </button>

            <button
              type="button"
              className="gestion-primary"
              disabled={!onApply || busy}
              onClick={() => onApply?.(filters)}
            >
              Aplicar filtros
            </button>
          </div>

          <p className="a1-filter-note">
            Los filtros de ruta, bus, conductor y agrupaci&oacute;n
            est&aacute;n disponibles. Los filtros de estado a&uacute;n
            no tienen soporte.
            Las alertas de calidad son globales.
          </p>
        </div>
      )}
    </section>
  )
}
