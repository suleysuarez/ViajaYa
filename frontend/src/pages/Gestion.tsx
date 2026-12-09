import type { IndicatorFilters } from './IndicadoresFiltros'
import {
  useState,
  forwardRef,
  useEffect,
  useRef,
  type FormEvent,
  type ReactNode,
} from 'react'

import {
  Pencil,
  Power,
  X,
  Plus,
  Save,
  CheckCircle,
  Route,
  Bus,
  Users,
  CalendarDays,
  LayoutDashboard,
  Ticket,
  CreditCard,
  ShoppingCart,
  Truck,
  Ban,
  Armchair,
  Search,
  SlidersHorizontal,
  Eye,
  Filter,
  RotateCcw,
  type LucideProps,
} from 'lucide-react'

import { apiRequest, ApiError, type Token } from '../services/api'
import { SubidaImagen } from '../components/SubidaImagen'
import { BusCardSkeleton, ModuleLoadingPill, TableSkeleton } from '../components/AdminModuleLoading'
import { Title, Notice, Empty } from '../components/UI'
import { Pagination } from '../components/Pagination'
import { day, money } from '../utils/format'
import { PAGE_SIZE } from '../utils/pagination'
import { indicatorsPath, type AdminIndicators } from '../utils/adminIndicators'
import { validateAdminForm, type FieldErrors } from '../utils/adminValidation'

import {
  AdminDashboard,
  AdminNavigation,
} from './AdminDashboard'

import { GestionClientes } from './GestionClientes'
import { GestionReportes } from './GestionReportes'

import './gestion-filters.css'
import './admin-dashboard.css'

type Row = Record<string, string | number>

type PaginatedRows = {
  registros: Row[]
  total: number
  estados: string[]
  page: number
  size: number
  total_paginas: number
}

//const PAGE_SIZE = 20

const catalogos = {
  Rutas: [
    'rutas',
    'id_ruta',
    'origen',
    'destino',
    'distancia_km',
    'duracion_estimada_min',
    'precio_base',
  ],

  Buses: [
    'buses',
    'id_bus',
    'placa',
    'modelo',
    'capacidad',
  ],

  Conductores: [
    'conductores',
    'id_conductor',
    'nombre',
    'documento',
    'licencia',
  ],
}

const ConductorIcon = forwardRef<SVGSVGElement, LucideProps>(
  ({ size = 24, ...props }, ref) => (
    <svg
      ref={ref}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      {...props}
    >
      <circle cx="8" cy="5" r="3" />
      <path d="M2 21v-4a6 6 0 0 1 9-5" />
      <circle cx="16" cy="16" r="6" />
      <circle cx="16" cy="16" r="1.4" />
      <path d="m11 13 4 2m6-2-4 2m-1 2v5" />
    </svg>
  ),
)

ConductorIcon.displayName = 'ConductorIcon'

const tabs = [
  { name: 'Dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { name: 'Rutas', icon: Route },
  { name: 'Buses', icon: Bus },
  { name: 'Conductores', icon: ConductorIcon },
  { name: 'Clientes', icon: Users },
  { name: 'Programación', icon: CalendarDays },
  { name: 'Despachos', icon: Truck },
  { name: 'Compras', icon: ShoppingCart },
  { name: 'Pagos', icon: CreditCard },
  { name: 'Tiquetes', icon: Ticket },
  { name: 'Cancelaciones', icon: Ban },
]

const nombres: Record<string, string> = {
  id_ruta: 'ID ruta',
  id_bus: 'ID bus',
  id_conductor: 'ID conductor',
  id_viaje: 'ID viaje',
  origen: 'Origen',
  destino: 'Destino',
  distancia_km: 'Distancia (km)',
  duracion_estimada_min: 'Duración (min)',
  precio_base: 'Precio base',
  estado: 'Estado',
  placa: 'Placa',
  modelo: 'Modelo',
  capacidad: 'Capacidad',
  nombre: 'Nombre',
  documento: 'Documento',
  licencia: 'Licencia',
  precio: 'Precio',
  ingresos: 'Ingresos netos',
  vendidos: 'Tiquetes vendidos',
  cancelaciones: 'Cancelaciones',
  reembolsos: 'Reembolsos',
  ocupacion_porcentaje: 'Ocupación promedio',
  viajes_proximos: 'Salidas próximas 24 h',
  baja_ocupacion: 'Viajes con baja ocupación',
  porcentaje_cancelaciones: 'Tasa de cancelación',
  ingreso_promedio_por_viaje: 'Ingreso promedio por viaje',
  fecha_salida: 'Fecha de salida',
  hora_salida: 'Hora de salida',
  fecha_llegada_estimada: 'Llegada estimada',
}

const etiqueta = (s: string) =>
  nombres[s] ||
  s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, ' ')

const camposNumericos = [
  'distancia_km',
  'duracion_estimada_min',
  'precio_base',
  'capacidad',
]

const camposMoneda = [
  'precio',
  'precio_base',
  'total',
  'valor',
  'monto',
  'recargo',
  'monto_reembolso',
  'recargo_aplicado',
]

type KPI = AdminIndicators

/* =========================================
   VENTANA EMERGENTE REUTILIZABLE
   ========================================= */

function Modal({
  title,
  busy,
  close,
  children,
  label = 'ViajaYa · Administración',
  subtitle,
  variant,
  headerExtra,
}: {
  title: string
  busy: boolean
  close: () => void
  children: ReactNode
  label?: string
  subtitle?: string
  variant?: string
  headerExtra?: ReactNode
}) {
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const element = dialog.current

    if (element && !element.open) {
      element.showModal()
    }

    return () => {
      if (element?.open) element.close()
    }
  }, [])

  return (
    <dialog
      ref={dialog}
      className={`gestion-modal ${variant ?? ''}`}
      aria-labelledby="gestion-modal-title"
      onCancel={(e) => {
        e.preventDefault()

        if (!busy) close()
      }}
    >
      <div className="gestion-modal-header">
        <div>
          <span className="gestion-modal-label">
            {label}
          </span>

          <h2 id="gestion-modal-title">
            {title}
          </h2>
          {subtitle && <p className="gestion-modal-subtitle">{subtitle}</p>}
        </div>

        {headerExtra && <div className="gestion-modal-header-extra">{headerExtra}</div>}

        <button
          type="button"
          className="gestion-close"
          aria-label="Cerrar ventana"
          disabled={busy}
          onClick={close}
        >
          <X size={21} />
        </button>
      </div>

      {children}
    </dialog>
  )
}

/* =========================================
   CENTRO DE OPERACIONES
   ========================================= */

export function Gestion({
  token,
  sidebarExpanded,
  onToggleSidebar,
}: {
  token: Token
  sidebarExpanded?: boolean
  onToggleSidebar?: () => void
}) {
  const [tab, T] = useState('Dashboard')

  const [rows, R] = useState<Row[]>([])
  const [loadedTab, setLoadedTab] = useState('')
  const [busStats, setBusStats] = useState({ total: 0, available: 0, capacity: 0 })
  const [busCapacityOptions, setBusCapacityOptions] = useState<number[]>([])
  const [capacityFilter, setCapacityFilter] = useState('')
  const [busFormOpen, setBusFormOpen] = useState(false)
  const [busDetail, setBusDetail] = useState<Row | null>(null)
  const [metrics, K] = useState<KPI | null>(null)

  const [createErrors, setCreateErrors] = useState<FieldErrors>({})
  const [editErrors, setEditErrors] = useState<FieldErrors>({})

  const [error, E] = useState('')
  const [failedTripId, setFailedTripId] = useState<string | null>(null)
  const [success, setSuccess] = useState('')

  const [busy, B] = useState(false)
  const [clientsBusy, setClientsBusy] = useState(false)
  const [rev, V] = useState(0)

  const [edit, setEdit] = useState<Row | null>(null)
  const [routeFormOpen, setRouteFormOpen] = useState(false)

  const [retirement, setRetirement] = useState<{
    path: string
    resource: 'bus' | 'ruta'
    name: string
  } | null>(null)

  const [retirementImpact, setRetirementImpact] = useState<{
    viajes: number
    tiquetes: number
    bloqueado: boolean
  } | null>(null)
  const [impactLoading, setImpactLoading] = useState(false)
  const [impactError, setImpactError] = useState('')
  const [retirementError, setRetirementError] = useState('')
  const [retirementConflict, setRetirementConflict] = useState(false)

  const [historyRoute, setHistoryRoute] = useState<Row | null>(null)
  const [historyImpact, setHistoryImpact] = useState<{
    viajes: number
    tiquetes: number
    bloqueado: boolean
  } | null>(null)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [routeHistoryLog, setRouteHistoryLog] = useState<
    Record<string, { action: string; detail: string; at: string }[]>
  >({})

  const [page, P] = useState(1)
  const [hasNextRemote, setHasNextRemote] = useState(false)

  const [totalRecords, setTotalRecords] = useState(0)
  const [remoteStates, setRemoteStates] = useState<string[]>([])

  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')

  useEffect(() => {
    if (!search) {
      setDebouncedSearch('')
      return
    }

    const timer = window.setTimeout(() => {
      setDebouncedSearch(search.trim())
    }, 300)

    return () => window.clearTimeout(timer)
  }, [search])

  const [statusFilter, setStatusFilter] = useState('')

  const [bus, S] = useState<number | null>(null)
  const [seats, H] = useState<Row[]>([])
  const [selectedSeatId, setSelectedSeatId] = useState<number | null>(null)
  const [seatCategory, setSeatCategory] = useState('ESTANDAR')
  const [seatSurcharge, setSeatSurcharge] = useState('0')
  const [applySeatRow, setApplySeatRow] = useState(false)
  const [seatSaving, setSeatSaving] = useState(false)

  const [from, F] = useState(day())
  const [until, U] = useState(day())
  const [indicatorFilters, setIndicatorFilters] =
    useState<IndicatorFilters>({
      id_ruta: '',
      id_bus: '',
      id_conductor: '',
      estado_viaje: '',
      estado_compra: '',
      agrupacion: 'dia',
    })

  const [catalogs, C] = useState<Record<string, Row[]>>({})

  const lock = useRef(false)

  const def = catalogos[tab as keyof typeof catalogos]

  const sched =
    tab === 'Programación' || tab === 'Despachos'

  /* =========================================
     BUSCADORES Y FILTROS
     ========================================= */

  const canFilter = Boolean(def || sched)

  const statusOptions = remoteStates
  const filteredRows = loadedTab === tab
    ? tab === 'Buses' && capacityFilter
      ? rows.filter((item) => String(item.capacidad) === capacityFilter)
      : rows
    : []
  // El catálogo de rutas muestra diez registros por página; los demás módulos conservan el tamaño general.
  const pageSize = tab === 'Rutas' ? 10 : tab === 'Buses' ? 12 : PAGE_SIZE
  const totalPages = Math.max(1, Math.ceil(totalRecords / pageSize))
  const currentPage = page
  const remotePage = page
  const offset = (currentPage - 1) * pageSize
  const visibleRows = tab === 'Buses' && capacityFilter
    ? rows.filter((item) => String(item.capacidad) === capacityFilter)
    : rows
  const visibleColumns = Object.keys(rows[0] ?? {}).filter(
    (key) => key !== 'imagen_public_id' && key !== 'imagen_url',
  )

  const hasNext = canFilter
    ? currentPage < totalPages
    : hasNextRemote

  /* =========================================
     CONEXIÓN CON EL BACKEND
     ========================================= */

  useEffect(() => {
    if (tab === 'Clientes' || tab === 'Reportes') {
      B(false)
      E('')
      return
    }

    let active = true

    B(true)
    E('')

    async function load() {
      if (tab === 'Dashboard') {
        const k = await apiRequest<KPI>(
          indicatorsPath({
            desde: from,
            hasta: until,
            agrupacion: indicatorFilters.agrupacion,
            id_ruta: indicatorFilters.id_ruta,
            id_bus: indicatorFilters.id_bus,
            id_conductor: indicatorFilters.id_conductor,
            estado_viaje: indicatorFilters.estado_viaje,
            estado_compra: indicatorFilters.estado_compra,
          }),
          token,
        )

        if (active) K(k)
      } else {
        const params = new URLSearchParams({
          page: String(remotePage),
          size: String(pageSize),
          buscar: debouncedSearch,
          estado: statusFilter,
        })

        const path = canFilter
          ? '/programacion/admin/listados/' +
            (def ? def[0] : 'viajes') +
            '?' + params.toString()
          : '/venta/admin/' +
            tab.toLowerCase() +
            '?size=' + pageSize +
            '&page=' + remotePage

        const [response, options, s, allBuses] = await Promise.all([
          canFilter
            ? apiRequest<PaginatedRows>(path, token)
            : apiRequest<Row[]>(path, token),

          sched
            ? Promise.all(
                ['rutas', 'buses', 'conductores'].map(
                  async (n) =>
                    [
                      n,
                      await apiRequest<Row[]>(
                        '/programacion/admin/' + n,
                        token,
                      ),
                    ] as const,
                ),
              ).then(Object.fromEntries)
            : Promise.resolve({}),

          bus
            ? apiRequest<Row[]>(
                '/programacion/buses/' + bus + '/sillas',
                token,
              )
            : Promise.resolve([]),

          tab === 'Buses'
            ? apiRequest<Row[]>('/programacion/admin/buses', token).catch(() => [])
            : Promise.resolve([]),
        ])

        const paginated = Array.isArray(response) ? null : response
        const items = Array.isArray(response)
          ? response
          : response.registros

        const nextAvailable =
          !canFilter &&
          items.length === pageSize &&
          (await apiRequest<Row[]>(
            '/venta/admin/' +
              tab.toLowerCase() +
              '?size=' + pageSize +
              '&page=' + (remotePage + 1),
            token,
          )).length > 0

        if (active) {
          if (paginated) {
            setTotalRecords(paginated.total)
            setRemoteStates(paginated.estados)

            const lastPage = Math.max(1, paginated.total_paginas)

            if (remotePage > lastPage) {
              P(lastPage)
              return
            }
          }

          R(items)
          setLoadedTab(tab)
          if (tab === 'Buses') {
            setBusStats({
              total: allBuses.length,
              available: allBuses.filter((item) => item.estado === 'DISPONIBLE').length,
              capacity: allBuses.reduce((sum, item) => sum + Number(item.capacidad || 0), 0),
            })
            setBusCapacityOptions([...new Set(allBuses.map((item) => Number(item.capacidad)).filter((value) => value > 0))].sort((a, b) => a - b))
          }
          C(options)
          H(s)
          if (bus && s.length && !s.some((seat) => Number(seat.id_silla) === selectedSeatId)) {
            setSelectedSeatId(Number(s[0].id_silla))
            setSeatCategory(String(s[0].categoria ?? 'ESTANDAR'))
            setSeatSurcharge(String(s[0].recargo ?? 0))
          }
          setHasNextRemote(nextAvailable)
        }
      }
    }

    load()
      .catch((e) => {
        if (active) {
          E(e instanceof Error ? e.message : 'No se pudieron cargar los registros.')

          if (tab !== 'Dashboard') {
            R([])
            setTotalRecords(0)
            setRemoteStates([])
            setHasNextRemote(false)
          }
        }
      })
      .finally(() => {
        if (active) B(false)
      })

    return () => {
      active = false
    }
  }, [tab, def, sched, token, from, until, rev, remotePage, bus, canFilter, debouncedSearch, statusFilter, indicatorFilters])

  /* =========================================
     GUARDAR CAMBIOS
     ========================================= */

  async function save(
    path: string,
    method: string,
    data?: unknown,
    message = 'Cambios guardados correctamente.',
  ) {
    if (lock.current) return

    lock.current = true

    setFailedTripId(null)
    B(true)
    E('')
    setSuccess('')

    try {
      await apiRequest(path, token, method, data)

      const routeMatch = path.match(/^\/programacion\/rutas(?:\/(\d+))?$/)
      if (routeMatch) {
        const routeId = routeMatch[1] ?? 'nueva'
        const now = new Date().toLocaleString('es-CO', {
          day: '2-digit',
          month: 'short',
          year: 'numeric',
          hour: '2-digit',
          minute: '2-digit',
        })
        const action = method === 'POST'
          ? 'Ruta creada'
          : message.includes('activada')
            ? 'Estado actualizado'
            : 'Ruta modificada'
        const detail = method === 'POST'
          ? 'Registro habilitado en el catálogo de rutas'
          : message
        setRouteHistoryLog((prev) => ({
          ...prev,
          [routeId]: [{ action, detail, at: now }, ...(prev[routeId] ?? [])],
        }))
      }

      setEdit(null)
      if (tab === 'Rutas' && method === 'POST') setRouteFormOpen(false)
      if (tab === 'Buses' && method === 'POST') setBusFormOpen(false)
      setSuccess(message)
      V((n) => n + 1)
    } catch (e) {
      const failedTrip = path.match(/^\/programacion\/viajes\/(\d+)\/cancelar$/)
      if (failedTrip) setFailedTripId(failedTrip[1])
      E(e instanceof Error ? e.message : 'No se pudo guardar el registro.')

      if (e instanceof ApiError && e.status === 422) {
        if (edit) {
          setEditErrors(e.fieldErrors)
        } else {
          setCreateErrors(e.fieldErrors)
        }
      }
    } finally {
      lock.current = false
      B(false)
    }
  }

  /* =========================================
     NAVEGACIÓN ADMINISTRATIVA
     ========================================= */

  function changeTab(name: string) {
    if (lock.current || name === tab) return

    setCreateErrors({})
    setEditErrors({})
    setFailedTripId(null)
    T(name)
    P(1)

    setSearch('')
    setDebouncedSearch('')
    setStatusFilter('')
    setEdit(null)

    S(null)
    setSelectedSeatId(null)
    R([])
    setTotalRecords(0)
    setRemoteStates([])
    setHasNextRemote(false)
    E('')

    setSuccess('')
  }

  function openEdit(row: Row) {
    setEditErrors({})
    E('')
    setSuccess('')
    setEdit(row)
  }

  function closeEdit() {
    if (lock.current) return
    setEditErrors({})

    setEdit(null)
    E('')
  }

  /* =========================================
     ACTIVAR Y DESACTIVAR REGISTROS
     ========================================= */

  function toggleStatus(row: Row) {
    if (!def || busy) return

    const path =
      '/programacion/' + def[0] + '/' + row[def[1]]

    if (tab === 'Buses' && row.estado === 'EN_MANTENIMIENTO') {
      void save(
        path,
        'PUT',
        {
          placa: row.placa,
          modelo: row.modelo,
          capacidad: row.capacidad,
          estado: 'DISPONIBLE',
        },
        'Bus activado correctamente.',
      )

      return
    }

    if (tab === 'Conductores' && row.estado === 'INACTIVO') {
      void save(
        path,
        'PUT',
        {
          nombre: row.nombre,
          documento: row.documento,
          licencia: row.licencia,
          estado: 'ACTIVO',
        },
        'Conductor activado correctamente.',
      )

      return
    }

    if (tab === 'Rutas' && row.estado === 'INACTIVA') {
      void save(
        path,
        'PUT',
        {
          origen: row.origen,
          destino: row.destino,
          distancia_km: row.distancia_km,
          duracion_estimada_min:
            row.duracion_estimada_min,
          precio_base: row.precio_base,
          estado: 'ACTIVA',
        },
        'Ruta activada correctamente.',
      )

      return
    }

    if (tab === 'Buses' || tab === 'Rutas') {
      setRetirementError('')
      setRetirementConflict(false)
      E('')
      setSuccess('')

      setRetirement({
        path,
        resource: tab === 'Buses' ? 'bus' : 'ruta',
        name: tab === 'Buses'
          ? String(row.placa)
          : `${row.origen} - ${row.destino}`,
      })

      return
    }

    const confirmed = window.confirm(
      '¿Estás seguro de que deseas desactivar este registro?',
    )

    if (!confirmed) return

    void save(
      path,
      'DELETE',
      undefined,
      'Registro desactivado correctamente.',
    )
  }

  /* =========================================
     CREAR Y EDITAR CATÁLOGOS
     ========================================= */

  useEffect(() => {
    if (!historyRoute) return

    let active = true
    setHistoryImpact(null)
    setHistoryLoading(true)

    apiRequest<{
      viajes: number
      tiquetes: number
      bloqueado: boolean
    }>(
      `/programacion/admin/impacto-retiro/rutas/${historyRoute.id_ruta}`,
      token,
    )
      .then((data) => {
        if (active) setHistoryImpact(data)
      })
      .catch(() => {
        if (active) setHistoryImpact(null)
      })
      .finally(() => {
        if (active) setHistoryLoading(false)
      })

    return () => {
      active = false
    }
  }, [historyRoute, token])

  useEffect(() => {
    if (!retirement) return

    let active = true
    setRetirementImpact(null)
    setImpactError('')
    setImpactLoading(true)

    const resource = retirement.resource === 'bus' ? 'buses' : 'rutas'
    const id = retirement.path.split('/').pop()

    apiRequest<{
      viajes: number
      tiquetes: number
      bloqueado: boolean
    }>(
      `/programacion/admin/impacto-retiro/${resource}/${id}`,
      token,
    )
      .then((data) => {
        if (!active) return
        setRetirementImpact(data)

        if (data.bloqueado) {
          setRetirementConflict(true)
          setRetirementError(
            'Existen viajes con tiquetes asociados. No se puede desactivar.'
          )
        }
      })
      .catch(() => {
        if (active) {
          setImpactError('No se pudo consultar el impacto. Cierra y vuelve a intentar.')
        }
      })
      .finally(() => {
        if (active) setImpactLoading(false)
      })

    return () => { active = false }
  }, [retirement, token])

  async function confirmRetirement() {
    if (
      !retirement || busy || lock.current || retirementConflict ||
      impactLoading || !retirementImpact || retirementImpact.bloqueado
    ) return

    lock.current = true
    B(true)
    setRetirementError('')

    try {
      await apiRequest(retirement.path, token, 'DELETE')

      setRetirement(null)
      setSuccess('Registro desactivado correctamente.')
      V((n) => n + 1)
    } catch (e) {
      setRetirementConflict(
        e instanceof ApiError && e.status === 409
      )

      setRetirementError(
        e instanceof Error
          ? e.message
          : 'No se pudo completar la desactivaci\u00f3n.'
      )
    } finally {
      lock.current = false
      B(false)
    }
  }

  function saveCatalog(
    e: FormEvent<HTMLFormElement>,
    record?: Row,
  ) {
    e.preventDefault()

    if (!def) return

    const data = Object.fromEntries(
      new FormData(e.currentTarget),
    )

    const errors = validateAdminForm(data)
    const setErrors = record ? setEditErrors : setCreateErrors

    setErrors(errors)

    if (Object.keys(errors).length > 0) return

    void save(
      '/programacion/' +
        def[0] +
        (record ? '/' + record[def[1]] : ''),
      record ? 'PUT' : 'POST',
      data,
      record
        ? 'Registro actualizado correctamente.'
        : 'Registro creado correctamente.',
    )
  }

  function catalogFields(record?: Row) {
    if (!def) return null

    const errors = record ? editErrors : createErrors
    const routePlaceholders: Record<string, string> = {
      origen: 'Ej. Cúcuta',
      destino: 'Ej. Pamplona',
      distancia_km: '75',
      duracion_estimada_min: '150',
      precio_base: '$ 32.000',
    }
    const routeLabels: Record<string, string> = {
      origen: 'Ciudad de origen',
      destino: 'Ciudad de destino',
      distancia_km: 'Distancia (km)',
      duracion_estimada_min: 'Duración estimada (min)',
      precio_base: 'Precio base (COP)',
    }

    return (
      <div className={tab === 'Rutas' && !record ? 'gestion-form-grid gestion-form-grid--rutas' : 'gestion-form-grid'}>
        {def.slice(2).filter((k) => !(tab === 'Rutas' && !record && k === 'estado')).map((k) => (
          <label key={k}>
            {tab === 'Rutas' && routeLabels[k] ? routeLabels[k] : etiqueta(k)}

            <input
              required
              name={k}
              defaultValue={record?.[k]}
              placeholder={tab === 'Rutas' && !record ? routePlaceholders[k] : undefined}
              aria-invalid={Boolean(errors[k])}
              aria-describedby={errors[k] ? (record ? 'edit-' : 'create-') + k + '-error' : undefined}
              type={
                camposNumericos.includes(k)
                  ? 'number'
                  : 'text'
              }
              min={
                camposNumericos.includes(k)
                  ? k === 'precio_base' ? '0.01' : '1'
                  : undefined
              }
              max={k === 'precio_base' ? '99999999.99' : undefined}
              step={k === 'precio_base' ? '0.01' : camposNumericos.includes(k) ? '1' : undefined}
              inputMode={camposNumericos.includes(k) ? 'decimal' : undefined}
            />
            {errors[k] && (
              <small
                className="gestion-field-error"
                id={(record ? 'edit-' : 'create-') + k + '-error'}
                role="alert"
              >
                {errors[k]}
              </small>
            )}
          </label>
        ))}

        {tab === 'Rutas' && !record && (
          <label className="gestion-route-state-field">
            Estado de la ruta
            <select name="estado" defaultValue="ACTIVA">
              <option value="ACTIVA">Activo</option>
              <option value="INACTIVA">Desactivado</option>
            </select>
          </label>
        )}

        {record && (
          <label>
            Estado

            <select
              name="estado"
              defaultValue={record.estado}
            >
              {(tab === 'Buses'
                ? [
                    'DISPONIBLE',
                    'EN_SERVICIO',
                    'EN_MANTENIMIENTO',
                  ]
                : tab === 'Rutas'
                  ? ['ACTIVA', 'INACTIVA']
                  : ['ACTIVO', 'INACTIVO']
              ).filter((v) => {
                if (tab === 'Buses' && v === 'EN_MANTENIMIENTO') {
                  return record.estado === v
                }

                if (tab === 'Rutas' && v === 'INACTIVA') {
                  return record.estado === v
                }

                return true
              }).map((v) => (
                <option key={v} value={v}>
                  {v.replace(/_/g, ' ')}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
    )
  }

  /* =========================================
     PROGRAMACIÓN Y REASIGNACIÓN
     ========================================= */

  function saveTrip(
    e: FormEvent<HTMLFormElement>,
    record?: Row,
  ) {
    e.preventDefault()

    const data = Object.fromEntries(
      new FormData(e.currentTarget),
    )

    const errors = validateAdminForm(data)
    const setErrors = record ? setEditErrors : setCreateErrors

    setErrors(errors)

    if (Object.keys(errors).length > 0) return

    void save(
      '/programacion/viajes' +
        (record
          ? '/' + record.id_viaje + '/asignacion'
          : ''),
      record ? 'PATCH' : 'POST',
      data,
    )
  }

  function tripFields(record?: Row) {
    const errors = record ? editErrors : createErrors
    return (
      <>
        <div className="gestion-form-grid">
          {Object.values(catalogos)
            .filter((d) => !record || d[0] !== 'rutas')
            .map(([k, id]) => (
              <label key={k}>
                {etiqueta(k)}

                <select
                  required
                  name={id}
                  defaultValue={record?.[id]}
                  aria-invalid={Boolean(errors[id])}
                  aria-describedby={errors[id] ? (record ? 'edit-' : 'create-') + id + '-error' : undefined}
                >
                  {(catalogs[k] || []).filter((r) => {
                     if (record && r[id] === record[id]) return true
                     if (k === 'rutas') return r.estado === 'ACTIVA'
                     if (k === 'buses') return r.estado === 'DISPONIBLE'
                     if (k === 'conductores') return r.estado === 'ACTIVO'
                     return true
                   }).map((r) => (
                    <option key={r[id]} value={r[id]}>
                      {r.placa ||
                        r.nombre ||
                        r.origen + ' → ' + r.destino}
                    </option>
                  ))}
                </select>
                {errors[id] && (
                  <small
                    className="gestion-field-error"
                    id={(record ? 'edit-' : 'create-') + id + '-error'}
                    role="alert"
                  >
                    {errors[id]}
                  </small>
                )}
              </label>
            ))}
        </div>

        {!record && (
          <div className="gestion-form-grid">
            {[
              ['fecha_salida', 'date'],
              ['hora_salida', 'time'],
              ['fecha_llegada_estimada', 'datetime-local'],
              ['precio', 'number'],
            ].map(([k, t]) => (
              <label key={k}>
                {etiqueta(k)}

                <input
                  required
                  name={k}
                  type={t}
                  aria-invalid={Boolean(errors[k])}
                  aria-describedby={errors[k] ? 'create-' + k + '-error' : undefined}
                  min={k === 'precio' ? '0.01' : undefined}
                  step={k === 'precio' ? '0.01' : undefined}
                />
                {errors[k] && (
                  <small
                    className="gestion-field-error"
                    id={'create-' + k + '-error'}
                    role="alert"
                  >
                    {errors[k]}
                  </small>
                )}
              </label>
            ))}
          </div>
        )}
      </>
    )
  }

  /* =========================================
     FORMATO DE TABLAS
     ========================================= */

  function renderCell(key: string, value: string | number, row?: Row) {
    if (key === 'estado') {
      const inactive = [
        'INACTIVA',
        'INACTIVO',
        'CANCELADO',
        'RECHAZADO',
        'ANULADO',
        'EXPIRADA',
        'EN_MANTENIMIENTO',
      ].includes(String(value))

      const estadoLabel = tab === 'Rutas'
        ? (value === 'ACTIVA' ? 'ACTIVO' : value === 'INACTIVA' ? 'DESACTIVADO' : String(value).replace(/_/g, ' '))
        : String(value).replace(/_/g, ' ')

      if (tab === 'Rutas' && row) {
        return (
          <button
            type="button"
            disabled={busy}
            className={
              'gestion-status gestion-status-toggle ' +
              (inactive
                ? 'gestion-status-inactive'
                : 'gestion-status-active')
            }
            aria-label={inactive ? 'Activar' : 'Desactivar'}
            title={inactive ? 'Clic para activar ruta' : 'Clic para desactivar ruta'}
            onClick={() => toggleStatus(row)}
          >
            {estadoLabel}
          </button>
        )
      }

      return (
        <span
          className={
            'gestion-status ' +
            (inactive
              ? 'gestion-status-inactive'
              : 'gestion-status-active')
          }
        >
          <i aria-hidden="true" />
          {estadoLabel}
        </span>
      )
    }

    if (tab === 'Rutas') {
      if (key === 'id_ruta') return `#${value}`
      if (key === 'distancia_km') return `${value} km`
      if (key === 'duracion_estimada_min') return `${value} min`
      if (key === 'origen' || key === 'destino') return <strong className="gestion-route-city">{String(value ?? '')}</strong>
      if (key === 'precio_base' && value != null) return <strong className="gestion-route-price">{money(Number(value))}</strong>
    }

    if (camposMoneda.includes(key) && value != null) {
      return money(Number(value))
    }

    return String(value ?? '')
  }

  /* =========================================
     NUEVA INTERFAZ ADMINISTRATIVA
     ========================================= */

  return (
    <main className="wrap section gestion-shell">

      {/* Menú lateral inteligente */}

      <AdminNavigation
        tabs={tabs}
        tab={tab}
        changeTab={changeTab}
        expanded={sidebarExpanded}
        onToggle={onToggleSidebar}
      />

      {/* Área principal */}

      <div className="gestion-workspace">

        <div className={tab === 'Rutas' ? 'gestion-heading gestion-heading--rutas' : 'gestion-heading'}>
          <div className="gestion-heading-copy">
            {tab === 'Dashboard' && <span className="gestion-sr-only">Centro de operaciones</span>}
            <Title
              title={tab === 'Dashboard' ? 'Dashboard' : tab}
              label={tab === 'Dashboard' || tab === 'Rutas' ? '' : 'Administración · ViajaYa'}
            />
            <p>
              {tab === 'Dashboard'
                ? 'Resumen de ventas y actividad operativa'
                : tab === 'Rutas'
                  ? 'Gestiona los trayectos, distancias, tiempos y tarifas base de ViajaYa'
                  : tab === 'Clientes'
                    ? 'Consulta los clientes registrados, sus compras y puntos.'
                    : tab === 'Reportes'
                      ? 'Genera informes y exporta los datos de ViajaYa.'
                      : 'Gestiona los registros y operaciones de ViajaYa.'}
            </p>
          </div>
          <div className="gestion-heading-status">
          <ModuleLoadingPill loading={tab === 'Clientes' ? clientsBusy : busy} />
          {tab === 'Dashboard' && (
            <span className="gestion-today-pill">
              <i aria-hidden="true" />
              Hoy · {new Date(day() + 'T00:00:00').toLocaleDateString('es-CO', { day: '2-digit', month: 'short', year: 'numeric' })}
            </span>
          )}
          {tab === 'Buses' && (
            <button type="button" className="gestion-rutas-create-btn" onClick={() => { setCreateErrors({}); E(''); setBusFormOpen(true) }}>
              <Plus size={18} aria-hidden="true" /> Registrar bus
            </button>
          )}
          {!['Dashboard', 'Rutas', 'Clientes', 'Reportes', 'Buses'].includes(tab) && (
            <button type="button" className="gestion-filter-refresh" onClick={() => V((n) => n + 1)} disabled={busy} aria-busy={busy} aria-label={`Actualizar ${tab}`} title={`Actualizar ${tab}`}>
              <RotateCcw size={16} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
            </button>
          )}
          {tab === 'Rutas' && (
            <button
              type="button"
              className="gestion-rutas-create-btn"
              onClick={() => setRouteFormOpen((open) => !open)}
              aria-expanded={routeFormOpen}
              aria-controls="gestion-rutas-create-form"
            >
              <Plus size={18} aria-hidden="true" />
              {routeFormOpen ? 'Cerrar formulario' : 'Crear nuevo registro'}
            </button>
          )}
          </div>
        </div>

            {tab === 'Buses' && (
              <section className="bus-kpi-grid" aria-label="Resumen de flota">
                <article className="bus-kpi-card"><div><span>Flota total</span><strong>{busStats.total} buses</strong></div><i><Bus size={22} /></i></article>
                <article className="bus-kpi-card"><div><span>Disponibles</span><strong>{busStats.available} activos</strong></div><i className="is-available"><CheckCircle size={22} /></i></article>
                <article className="bus-kpi-card"><div><span>Capacidad instalada</span><strong>{busStats.capacity} sillas</strong></div><i className="is-seats"><Armchair size={22} /></i></article>
              </section>
            )}

        {/* Mensajes del sistema */}

        {error && !edit && <Notice>{error}</Notice>}

        {success && (
          <div className="gestion-success" role="status">
            <CheckCircle size={19} />
            {success}
          </div>
        )}


        {/* Nuevo dashboard con gráficos reales */}

        {tab === 'Clientes' ? (
          <GestionClientes token={token} onLoadingChange={setClientsBusy} />
        ) : tab === 'Reportes' ? (
          <GestionReportes token={token} />
        ) : tab === 'Dashboard' ? (
          <AdminDashboard
              token={token}
            metrics={metrics}
            from={from}
            until={until}
            setFrom={F}
            setUntil={U}
            indicatorFilters={indicatorFilters}
            setIndicatorFilters={setIndicatorFilters}
            busy={busy}
            error={error}
            refresh={() => V((n) => n + 1)}
          />
        ) : (
          <>

            {/* Crear registros */}

            {def && tab !== 'Rutas' && tab !== 'Buses' && (
              <form
                key={tab + rev}
                className="card stack gestion-card"
                noValidate
                onChange={() => setCreateErrors({})}
                onSubmit={(e) => saveCatalog(e)}
              >
                <div className="gestion-card-header">
                  <h2>Agregar registro</h2>
                </div>
                {catalogFields()}
                <div className="gestion-form-actions">
                  <button type="submit" className="gestion-primary" disabled={busy}>
                    <Plus size={18} />
                    Crear registro
                  </button>
                </div>
              </form>
            )}

            {tab === 'Buses' && busFormOpen && (
              <Modal
                title="Registrar bus"
                label="OPERACIÓN · BUSES"
                subtitle="Registra un vehículo en la flota de ViajaYa."
                variant="gestion-route-create-modal"
                busy={busy}
                close={() => { if (!lock.current) { setBusFormOpen(false); setCreateErrors({}); E('') } }}
              >
                <form className="gestion-route-create-form" noValidate onChange={() => setCreateErrors({})} onSubmit={(e) => saveCatalog(e)}>
                  {error && <Notice>{error}</Notice>}
                  {catalogFields()}
                  <label className="gestion-route-state-field">
                    Estado del bus
                    <select name="estado" defaultValue="DISPONIBLE">
                      <option value="DISPONIBLE">Disponible</option>
                      <option value="EN_SERVICIO">En servicio</option>
                      <option value="EN_MANTENIMIENTO">En mantenimiento</option>
                    </select>
                  </label>
                  <div className="gestion-modal-actions gestion-route-create-actions">
                    <button type="button" className="gestion-secondary" disabled={busy} onClick={() => setBusFormOpen(false)}>Cancelar</button>
                    <button type="submit" className="gestion-primary" disabled={busy}><Plus size={18} />{busy ? 'Guardando…' : 'Guardar bus'}</button>
                  </div>
                </form>
              </Modal>
            )}

            {tab === 'Rutas' && routeFormOpen && (
              <Modal
                title="Crear nuevo registro"
                label="● OPERACIÓN · RUTAS"
                subtitle="Registra un trayecto con su distancia, duración estimada y tarifa base."
                variant="gestion-route-create-modal"
                busy={busy}
                close={() => {
                  if (lock.current) return
                  setRouteFormOpen(false)
                  setCreateErrors({})
                  E('')
                }}
              >
                <form
                  id="gestion-rutas-create-form"
                  className="gestion-route-create-form"
                  key={'ruta-' + rev}
                  noValidate
                  onChange={() => setCreateErrors({})}
                  onSubmit={(e) => saveCatalog(e)}
                >
                  {error && <Notice>{error}</Notice>}
                  {catalogFields()}
                  <div className="gestion-modal-actions gestion-route-create-actions">
                    <button
                      type="button"
                      className="gestion-secondary"
                      disabled={busy}
                      onClick={() => {
                        setRouteFormOpen(false)
                        setCreateErrors({})
                        E('')
                      }}
                    >
                      Cancelar
                    </button>
                    <button type="submit" className="gestion-primary" disabled={busy}>
                      <Plus size={18} />
                      {busy ? 'Guardando…' : 'Guardar ruta'}
                    </button>
                  </div>
                </form>
              </Modal>
            )}

            {/* Configuración visual de sillas */}
            {bus !== null && tab === 'Buses' && (
              <Modal
                title="Configuración de sillas"
                label={"OPERACIÓN · BUSES · BUS #" + bus}
                subtitle={seats.length + " sillas · Selecciona una silla para editar su categoría"}
                variant="bus-seats-modal"
                busy={seatSaving}
                close={() => {
                  if (!seatSaving) {
                    S(null)
                    setSelectedSeatId(null)
                  }
                }}
                headerExtra={
                  <div className="bus-seat-legend">
                    <span><i className="is-premium" /> Premium</span>
                    <span><i className="is-standard" /> Estándar</span>
                    <span><i className="is-vip" /> VIP</span>
                    <span><i className="is-selected" /> Seleccionada</span>
                  </div>
                }
              >
                {error && <Notice>{error}</Notice>}
                {(() => {
                  const selectedSeat = seats.find((seat) => Number(seat.id_silla) === selectedSeatId) ?? seats[0]
                  const selectedNumber = Number(selectedSeat?.numero_silla ?? 0)
                  const selectedRow = selectedNumber ? Math.ceil(selectedNumber / 4) : 1
                  const rowSeats = seats.filter((seat) => Math.ceil(Number(seat.numero_silla) / 4) === selectedRow)

                  const updateSelection = (seat: Row) => {
                    setSelectedSeatId(Number(seat.id_silla))
                    setSeatCategory(String(seat.categoria ?? 'ESTANDAR'))
                    setSeatSurcharge(String(seat.recargo ?? 0))
                    setApplySeatRow(false)
                    E('')
                  }

                  const saveSeatConfiguration = async () => {
                    if (!selectedSeat || seatSaving) return
                    const surcharge = Number(seatSurcharge)

                    if (!Number.isFinite(surcharge) || surcharge < 0 || surcharge > 99999999.99) {
                      E('El recargo debe ser un valor válido entre $0 y $99.999.999,99.')
                      return
                    }
                    if (seatCategory === 'ESTANDAR' && surcharge !== 0) {
                      E('Las sillas estándar utilizan la tarifa base y no tienen recargo.')
                      return
                    }
                    if (seatCategory !== 'ESTANDAR' && surcharge <= 0) {
                      E('Las categorías Premium y VIP requieren un recargo mayor que cero.')
                      return
                    }

                    const targets = applySeatRow ? rowSeats : [selectedSeat]
                    setSeatSaving(true)
                    E('')
                    try {
                      await Promise.all(targets.map((seat) =>
                        apiRequest(
                          '/programacion/buses/' + bus + '/sillas/' + seat.id_silla,
                          token,
                          'PUT',
                          { categoria: seatCategory, recargo: surcharge },
                        ),
                      ))
                      H((previous) => previous.map((seat) =>
                        targets.some((target) => target.id_silla === seat.id_silla)
                          ? { ...seat, categoria: seatCategory, recargo: surcharge }
                          : seat,
                      ))
                      setSuccess(targets.length > 1 ? 'Configuración aplicada a toda la fila.' : 'Configuración de silla guardada.')
                      V((value) => value + 1)
                    } catch (saveError) {
                      E(saveError instanceof Error ? saveError.message : 'No se pudo guardar la configuración.')
                    } finally {
                      setSeatSaving(false)
                    }
                  }

                  return (
                    <div className="bus-seat-config">
                      <section className="bus-seat-map" aria-label="Mapa de sillas del bus">
                        <div className="bus-seat-front">
                          <span className="bus-seat-driver"><Users size={17} /> Conductor</span>
                          <strong>FRENTE DEL BUS</strong>
                          <span className="bus-seat-door">Puerta</span>
                        </div>
                        <div className="bus-seat-rows">
                          {Array.from({ length: Math.ceil(seats.length / 4) }, (_, rowIndex) => {
                            const row = seats.filter((seat) => Math.ceil(Number(seat.numero_silla) / 4) === rowIndex + 1)
                            return (
                              <div className="bus-seat-row" key={rowIndex}>
                                <div className="bus-seat-pair">
                                  {row.slice(0, 2).map((seat) => (
                                    <button
                                      type="button"
                                      key={seat.id_silla}
                                      className={'bus-seat ' + (Number(seat.id_silla) === selectedSeatId ? 'is-selected' : seat.categoria === 'ESTANDAR' ? 'is-standard' : seat.categoria === 'VIP' ? 'is-vip' : 'is-premium')}
                                      onClick={() => updateSelection(seat)}
                                      aria-pressed={Number(seat.id_silla) === selectedSeatId}
                                    >
                                      <strong>{String(seat.numero_silla).padStart(2, '0')}</strong>
                                      <small>{seat.categoria === 'ESTANDAR' ? 'Base' : '+$' + Number(seat.recargo || 0).toLocaleString('es-CO')}</small>
                                    </button>
                                  ))}
                                </div>
                                <span className="bus-seat-row-label">F{rowIndex + 1}</span>
                                <div className="bus-seat-pair">
                                  {row.slice(2, 4).map((seat) => (
                                    <button
                                      type="button"
                                      key={seat.id_silla}
                                      className={'bus-seat ' + (Number(seat.id_silla) === selectedSeatId ? 'is-selected' : seat.categoria === 'ESTANDAR' ? 'is-standard' : seat.categoria === 'VIP' ? 'is-vip' : 'is-premium')}
                                      onClick={() => updateSelection(seat)}
                                      aria-pressed={Number(seat.id_silla) === selectedSeatId}
                                    >
                                      <strong>{String(seat.numero_silla).padStart(2, '0')}</strong>
                                      <small>{seat.categoria === 'ESTANDAR' ? 'Base' : '+$' + Number(seat.recargo || 0).toLocaleString('es-CO')}</small>
                                    </button>
                                  ))}
                                </div>
                              </div>
                            )
                          })}
                        </div>
                      </section>

                      <aside className="bus-seat-editor">
                        <span className="bus-seat-editor-kicker">EDICIÓN RÁPIDA</span>
                        <h3>Silla {String(selectedNumber).padStart(2, '0')}</h3>
                        <p>Fila {selectedRow} · {selectedNumber ? (selectedNumber % 4 === 1 ? 'Ventana izq.' : selectedNumber % 4 === 2 ? 'Pasillo izq.' : selectedNumber % 4 === 3 ? 'Pasillo der.' : 'Ventana der.') : 'Selecciona una silla'}</p>

                        <label className="bus-seat-field-label">Categoría</label>
                        <div className="bus-seat-category-control">
                          {[
                            { value: 'ESTANDAR', label: 'Estándar' },
                            { value: 'PREFERENCIAL', label: 'Premium' },
                            { value: 'VIP', label: 'VIP' },
                          ].map((option) => (
                            <button
                              type="button"
                              key={option.value}
                              className={seatCategory === option.value ? 'is-active' : ''}
                              onClick={() => {
                                setSeatCategory(option.value)
                                if (option.value === 'ESTANDAR') setSeatSurcharge('0')
                                else if (Number(seatSurcharge) <= 0) setSeatSurcharge('6000')
                              }}
                            >
                              {option.label}
                            </button>
                          ))}
                        </div>

                        <label className="bus-seat-field-label" htmlFor="bus-seat-surcharge">Recargo adicional</label>
                        <div className="bus-seat-money-input">
                          <span>$</span>
                          <input
                            id="bus-seat-surcharge"
                            type="number"
                            min="0"
                            max="99999999.99"
                            step="1"
                            value={seatSurcharge}
                            onChange={(event) => setSeatSurcharge(event.target.value)}
                          />
                          <span>COP</span>
                        </div>

                        <span className="bus-seat-field-label">Aplicar cambios a</span>
                        <div className="bus-seat-apply-control">
                          <button type="button" className={!applySeatRow ? 'is-active' : ''} onClick={() => setApplySeatRow(false)}>Solo esta silla</button>
                          <button type="button" className={applySeatRow ? 'is-active' : ''} onClick={() => setApplySeatRow(true)}>Toda la fila</button>
                        </div>

                        <button
                          type="button"
                          className="bus-seat-save"
                          disabled={seatSaving || !selectedSeat}
                          onClick={() => void saveSeatConfiguration()}
                        >
                          {seatSaving ? 'Guardando configuración…' : 'Guardar configuración'}
                        </button>
                      </aside>
                    </div>
                  )
                })()}
              </Modal>
            )}

            {/* Programación de viajes */}

            {tab === 'Programación' && (
              <form
                key={'viaje-' + rev}
                className="card stack gestion-card"
                noValidate
                onChange={() => setCreateErrors({})}
                onSubmit={(e) => saveTrip(e)}
              >
                <h2>Programar viaje</h2>

                {tripFields()}

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Plus size={18} />
                  Programar viaje
                </button>
              </form>
            )}

            {/* Buscadores y filtros */}

            {canFilter && tab === 'Rutas' && (
              <section
                className="card gestion-filters gestion-rutas-filters"
                aria-label="Filtros de registros"
              >
                <span className="gestion-rutas-filter-label">
                  <Filter size={15} aria-hidden="true" />
                  FILTRAR
                </span>

                <span className="gestion-filter-search">
                  <Search size={16} aria-hidden="true" />
                  <input
                    type="search"
                    aria-label="Buscar origen o destino"
                    maxLength={100}
                    placeholder="Buscar origen o destino..."
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value)
                      P(1)
                    }}
                  />
                </span>

                <div className="gestion-rutas-status-tabs" role="group" aria-label="Filtrar por estado">
                  {[
                    { label: 'Todos', value: '' },
                    { label: 'Activo', value: 'ACTIVA' },
                    { label: 'Desactivado', value: 'INACTIVA' },
                  ].map((option) => (
                    <button
                      key={option.label}
                      type="button"
                      className={statusFilter === option.value ? 'is-active' : ''}
                      aria-pressed={statusFilter === option.value}
                      onClick={() => { setStatusFilter(option.value); P(1) }}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>

                <button type="button" className="gestion-filter-refresh" onClick={() => V((n) => n + 1)} disabled={busy} aria-busy={busy} aria-label="Actualizar rutas" title="Actualizar rutas">
                  <RotateCcw size={16} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                </button>

                <button
                  type="button"
                  className="gestion-rutas-clear"
                  disabled={busy || (!search && !statusFilter)}
                  aria-busy={busy}
                  aria-label="Restablecer filtros"
                  title="Restablecer filtros"
                  onClick={() => {
                    setSearch('')
                    setStatusFilter('')
                    P(1)
                    V((n) => n + 1)
                  }}
                >
                  <RotateCcw size={17} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                </button>
              </section>
            )}

            {canFilter && tab !== 'Rutas' && (
              <section
                className="card gestion-filters"
                aria-label="Filtros de registros"
              >
                <div className="gestion-filters-heading">
                  <h3>
                    <SlidersHorizontal
                      size={18}
                      aria-hidden="true"
                    />

                    Buscar y filtrar registros
                  </h3>

                  <small aria-live="polite">
                    {`${rows.length} de ${totalRecords} registros`}
                  </small>
                  <button type="button" className="gestion-filter-refresh" onClick={() => V((n) => n + 1)} disabled={busy} aria-busy={busy} aria-label="Actualizar registros" title="Actualizar registros">
                    <RotateCcw size={16} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                  </button>
                </div>

                <div className="gestion-filters-fields">
                  <label>
                    Buscar

                    <span className="gestion-filter-search">
                      <Search size={18} aria-hidden="true" />

                      <input
                        type="search"
                        maxLength={100}
                        placeholder={
                          tab === 'Rutas'
                            ? 'Buscar origen o destino...'
                            : tab === 'Buses'
                              ? 'Buscar placa o modelo...'
                              : tab === 'Conductores'
                                ? 'Buscar nombre o documento...'
                                : 'Buscar viaje...'
                        }
                        value={search}
                        onChange={(e) => {
                          setSearch(e.target.value)
                          P(1)
                        }}
                      />
                    </span>
                  </label>

                  <label>
                    Estado

                    <select
                      value={statusFilter}
                      onChange={(e) => {
                        setStatusFilter(e.target.value)
                        P(1)
                      }}
                    >
                      <option value="">
                        Todos los estados
                      </option>

                      {statusOptions.map((status) => (
                        <option key={status} value={status}>
                          {status.replace(/_/g, ' ')}
                        </option>
                      ))}
                    </select>
                  </label>

                  {tab === 'Buses' && (
                    <label>
                      Capacidad
                      <select value={capacityFilter} onChange={(e) => { setCapacityFilter(e.target.value); P(1) }}>
                        <option value="">Todas</option>
                        {busCapacityOptions.map((value) => <option key={value} value={String(value)}>{value} sillas</option>)}
                      </select>
                    </label>
                  )}

                  <button
                    type="button"
                    className="secondary"
                    disabled={!search && !statusFilter && !capacityFilter}
                    onClick={() => {
                      setSearch('')
                      setStatusFilter('')
                      setCapacityFilter('')
                      P(1)
                    }}
                  >
                    <X size={16} aria-hidden="true" />
                    Limpiar filtros
                  </button>
                </div>
              </section>
            )}

            {/* Tabla de registros */}

            {busy && filteredRows.length === 0 ? (
              tab === 'Buses' ? <BusCardSkeleton /> : <TableSkeleton columns={tab === 'Rutas' ? 8 : tab === 'Conductores' ? 6 : 7} />
            ) : filteredRows.length > 0 ? (
              tab === 'Buses' ? (
                <section className="bus-card-grid" aria-label="Flota de buses">
                  {visibleRows.map((item, index) => (
                    <article className="bus-fleet-card" key={item.id_bus}>
                      <div className="bus-fleet-card-top">
                        <div className="bus-fleet-identity"><strong>{item.placa}</strong><span>#{offset + index + 1}</span></div>
                        <span className={'bus-fleet-status ' + (item.estado === 'DISPONIBLE' ? 'is-available' : item.estado === 'EN_SERVICIO' ? 'is-service' : 'is-disabled')}>
                          {item.estado === 'DISPONIBLE' ? 'DISPONIBLE' : item.estado === 'EN_SERVICIO' ? 'EN SERVICIO' : 'EN MANTENIMIENTO'}
                        </span>
                      </div>
                      <div className="bus-fleet-data"><span>Modelo</span><strong>{item.modelo}</strong></div>
                      <div className="bus-fleet-data"><span>Capacidad</span><strong>{item.capacidad} sillas</strong></div>
                      <div className="bus-fleet-actions">
                        <button type="button" className="bus-seats-button" disabled={busy} onClick={() => { setSelectedSeatId(null); E(''); S(Number(item.id_bus)) }}><Armchair size={15} /> Sillas</button>
                        <div>
                          <button type="button" className="gestion-rutas-icon-btn" aria-label={'Ver bus ' + item.placa} title="Ver detalles" disabled={busy} onClick={() => setBusDetail(item)}><Eye size={16} /></button>
                          <button type="button" className="gestion-edit" disabled={busy} onClick={() => openEdit(item)}><Pencil size={15} /> Editar</button>
                        </div>
                      </div>
                    </article>
                  ))}
                </section>
              ) : (
              <div className={tab === 'Rutas' ? 'card gestion-rutas-table-card' : ''}>
                {tab === 'Rutas' && (
                  <div className="gestion-rutas-table-head">
                    <div className="gestion-rutas-table-title">
                      <h2>Listado de rutas</h2>
                    </div>
                    <span className="gestion-rutas-page-meta">
                      Página {currentPage} de {Math.max(1, totalPages)}
                    </span>
                  </div>
                )}

                <div className={tab === 'Rutas' ? 'table-scroll gestion-table gestion-table--rutas' : 'table-scroll gestion-table'}>
                  <table>
                    <caption className={tab === 'Rutas' ? 'gestion-sr-only' : undefined}>
                      {tab} · {filteredRows.length} registros
                    </caption>

                    <thead>
                      <tr>
                        {visibleColumns.map((k) => (
                          <th key={k}>
                            {tab === 'Rutas' && k === 'id_ruta'
                              ? 'ID'
                              : tab === 'Rutas' && k === 'distancia_km'
                                ? 'Distancia'
                                : tab === 'Rutas' && k === 'duracion_estimada_min'
                                  ? 'Duración'
                                  : etiqueta(k)}
                          </th>
                        ))}

                        {(def || sched) && (
                          <th>Acciones</th>
                        )}
                      </tr>
                    </thead>

                    <tbody>
                      {visibleRows.map((r, i) => (
                        <tr
                          key={def ? r[def[1]] : r.id_viaje ?? i}
                        >
                          {visibleColumns.map((k) => (
                            <td key={k}>
                              {renderCell(k, r[k], r)}
                            </td>
                          ))}

                          {def && (
                            <td>
                              <div className={tab === 'Rutas' ? 'gestion-actions gestion-actions--rutas' : 'gestion-actions'}>
                                {tab === 'Rutas' ? (
                                  <>
                                    <button
                                      type="button"
                                      disabled={busy}
                                      className="gestion-rutas-icon-btn"
                                      aria-label="Ver historial de la ruta"
                                      title="Ver historial"
                                      onClick={() => setHistoryRoute(r)}
                                    >
                                      <Eye size={15} aria-hidden="true" />
                                    </button>
                                    <button
                                      type="button"
                                      className="gestion-edit gestion-rutas-edit-btn"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={14} aria-hidden="true" />
                                      Editar
                                    </button>
                                  </>
                                ) : (
                                  <>
                                    <button
                                      type="button"
                                      className="gestion-edit"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={15} />
                                      Editar
                                    </button>

                                    <button
                                      type="button"
                                      disabled={busy}
                                      className={
                                        ((tab === 'Conductores' && r.estado === 'INACTIVO') ||
                                        (tab === 'Buses' && r.estado === 'EN_MANTENIMIENTO'))
                                          ? 'gestion-activar'
                                          : 'gestion-desactivar'
                                      }
                                      onClick={() => toggleStatus(r)}
                                    >
                                      <Power size={15} />

                                      {((tab === 'Conductores' && r.estado === 'INACTIVO') ||
                                        (tab === 'Buses' && r.estado === 'EN_MANTENIMIENTO'))
                                        ? 'Activar'
                                        : 'Desactivar'}
                                    </button>

                                    {tab === 'Buses' && (
                                      <button
                                        type="button"
                                        className="gestion-edit"
                                        disabled={busy}
                                        onClick={() =>
                                          S(Number(r.id_bus))
                                        }
                                      >
                                        <Armchair size={15} />
                                        Sillas
                                      </button>
                                    )}
                                  </>
                                )}
                              </div>
                            </td>
                          )}

                        {sched && (
                          <td>
                            <div className="gestion-actions">

                              {tab === 'Despachos' ? (
                                (r.estado === 'PROGRAMADO' ||
                                  r.estado === 'EN_CURSO') && (
                                  <button
                                    className="gestion-edit"
                                    disabled={busy}
                                    onClick={() =>
                                      void save(
                                        '/programacion/viajes/' +
                                          r.id_viaje +
                                          '/despacho?estado=' +
                                          (r.estado ===
                                          'PROGRAMADO'
                                            ? 'EN_CURSO'
                                            : 'FINALIZADO'),
                                        'PATCH',
                                      )
                                    }
                                  >
                                    {r.estado === 'PROGRAMADO'
                                      ? 'Registrar salida'
                                      : 'Finalizar'}
                                  </button>
                                )
                              ) : (
                                r.estado === 'PROGRAMADO' && (
                                  <>
                                    <button
                                      className="gestion-edit"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={15} />
                                      Reasignar
                                    </button>

                                    <button
                                      className="gestion-desactivar"
                                      disabled={busy}
                                      onClick={() => {
                                        if (
                                          window.confirm(
                                            '¿Cancelar este viaje?',
                                          )
                                        ) {
                                          void save(
                                            '/programacion/viajes/' +
                                              r.id_viaje +
                                              '/cancelar',
                                            'PATCH',
                                          )
                                        }
                                      }}
                                    >
                                      Cancelar viaje
                                    </button>
                                    {error && failedTripId === String(r.id_viaje) && (
                                      <Notice>{error}</Notice>
                                    )}
                                  </>
                                )
                              )}
                            </div>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {tab === 'Rutas' && (visibleRows.length > 0 || currentPage > 1) && (
                <div className="gestion-rutas-table-footer">
                  <span className="gestion-rutas-showing" aria-live="polite">
                    Mostrando {offset + 1}–{offset + visibleRows.length} de {totalRecords} rutas
                  </span>
                  <Pagination
                    page={currentPage}
                    pages={Math.max(1, totalPages)}
                    onChange={(next) => P(next)}
                    label="Paginación de rutas"
                  />
                </div>
              )}
              </div>
              )
            ) : (
              !busy && (
                <Empty
                  title={
                    canFilter && (search || statusFilter)
                      ? 'Sin resultados'
                      : 'Sin registros'
                  }
                >
                  {canFilter && (search || statusFilter)
                    ? 'No se encontraron registros con estos filtros.'
                    : 'Los movimientos aparecerán aquí.'}
                </Empty>
              )
            )}

            {/* Paginación */}

            {tab !== 'Rutas' && (visibleRows.length > 0 || currentPage > 1 || (tab === 'Buses' && totalRecords > 0)) && (
              <nav
                className="clientes-pagination"
                aria-label="Paginacion de registros"
              >
                {tab !== 'Buses' && (
                  <button
                    type="button"
                    className="gestion-secondary"
                    disabled={currentPage <= 1 || busy}
                    onClick={() => P(currentPage - 1)}
                  >
                    Anterior
                  </button>
                )}

                <span aria-live="polite">
                  {visibleRows.length > 0
                    ? `Mostrando ${offset + 1}-${offset + visibleRows.length}`
                    : 'Sin registros'}
                  {canFilter && ` de ${totalRecords}`}
                  {' | Página '}{currentPage}
                  {canFilter && ` de ${totalPages}`}
                </span>

                {tab === 'Buses' ? (
                  <Pagination page={currentPage} pages={Math.max(1, totalPages)} onChange={P} label="Paginación de buses" />
                ) : (
                  <button
                    type="button"
                    className="gestion-secondary"
                    disabled={!hasNext || busy}
                    onClick={() => P(currentPage + 1)}
                  >
                    Siguiente
                  </button>
                )}
              </nav>
            )}
          </>
        )}

        {/* Ventana emergente de edición */}

        {busDetail && tab === 'Buses' && (
          <Modal title={'Bus ' + String(busDetail.placa)} busy={false} close={() => setBusDetail(null)}>
            <div className="bus-detail-grid">
              <div><span>Placa</span><strong>{busDetail.placa}</strong></div>
              <div><span>Modelo</span><strong>{busDetail.modelo}</strong></div>
              <div><span>Capacidad</span><strong>{busDetail.capacidad} sillas</strong></div>
              <div><span>Estado</span><strong>{String(busDetail.estado).replace(/_/g, ' ')}</strong></div>
            </div>
            <div className="gestion-modal-actions"><button type="button" className="gestion-secondary" onClick={() => setBusDetail(null)}>Cerrar</button></div>
          </Modal>
        )}

        {historyRoute && (
          <Modal
            title={`Historial de ruta · #${historyRoute.id_ruta}`}
            busy={false}
            close={() => setHistoryRoute(null)}
          >
            <div className="stack gestion-route-history">
              <div className="gestion-route-history-summary">
                <div>
                  <small>Trayecto</small>
                  <strong>{historyRoute.origen} — {historyRoute.destino}</strong>
                </div>
                <div>
                  <small>Distancia / Duración</small>
                  <strong>{historyRoute.distancia_km} km · {historyRoute.duracion_estimada_min} min</strong>
                </div>
                <div>
                  <small>Precio base</small>
                  <strong>{money(Number(historyRoute.precio_base))}</strong>
                </div>
                <div>
                  <small>Estado actual</small>
                  <strong>{historyRoute.estado === 'ACTIVA' ? 'ACTIVO' : 'DESACTIVADO'}</strong>
                </div>
              </div>

              <div className="gestion-route-history-impact">
                <strong>Actividad operativa</strong>
                {historyLoading ? (
                  <p>Consultando viajes y tiquetes asociados…</p>
                ) : historyImpact ? (
                  <p>
                    {historyImpact.viajes} viajes programados · {historyImpact.tiquetes} tiquetes asociados
                  </p>
                ) : (
                  <p>Sin datos operativos adicionales disponibles.</p>
                )}
              </div>

              <div className="gestion-route-history-timeline">
                <strong>Registro de creación y modificaciones</strong>
                <ul>
                  {(routeHistoryLog[String(historyRoute.id_ruta)] ?? []).map((entry, idx) => (
                    <li key={idx}>
                      <span>{entry.action}</span>
                      <small>{entry.detail} · {entry.at}</small>
                    </li>
                  ))}
                  {historyRoute.actualizado_en && (
                    <li>
                      <span>Última modificación registrada</span>
                      <small>{String(historyRoute.actualizado_en)}</small>
                    </li>
                  )}
                  <li>
                    <span>Creación en catálogo</span>
                    <small>
                      {historyRoute.creado_en
                        ? String(historyRoute.creado_en)
                        : `Ruta #${historyRoute.id_ruta} registrada en el catálogo de ViajaYa`}
                    </small>
                  </li>
                </ul>
              </div>
            </div>
          </Modal>
        )}

        {retirement && (
          <Modal
            title={retirementConflict
              ? 'Operaci\u00f3n bloqueada'
              : 'Confirmar desactivaci\u00f3n'}
            busy={busy}
            close={() => {
              if (!lock.current) setRetirement(null)
            }}
          >
            <div className="stack">
              <h3>{retirement.name}</h3>

              {impactLoading && (
                <p role="status">Consultando viajes y tiquetes asociados...</p>
              )}

              {impactError && (
                <p role="alert">{impactError}</p>
              )}

              {retirementImpact && (
                <div className="stack" aria-live="polite">
                  <p>Viajes afectados: <strong>{retirementImpact.viajes}</strong></p>
                  <p>Tiquetes asociados: <strong>{retirementImpact.tiquetes}</strong></p>
                </div>
              )}


              {retirementConflict ? (
                <div role="alert">
                  <Notice>{retirementError}</Notice>
                  <p>
                    Revisa los viajes asociados y resuelve
                    las restricciones indicadas por el servidor
                    antes de intentar retirar este registro.
                  </p>
                </div>
              ) : (
                <>
                  <Notice>
                    Desactivar este {retirement.resource} puede
                    afectar viajes programados y tiquetes vendidos.
                  </Notice>

                  <p>
                    El servidor debe validar las restricciones
                    antes de completar la operaci&oacute;n.
                  </p>

                  {retirementError && (
                    <div role="alert">
                      <Notice>{retirementError}</Notice>
                    </div>
                  )}
                </>
              )}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={() => setRetirement(null)}
                >
                  {retirementConflict ? 'Cerrar' : 'Cancelar'}
                </button>

                {retirementConflict ? (
                  <button
                    type="button"
                    className="gestion-primary"
                    disabled={busy}
                    onClick={() => {
                      setRetirement(null)
                      changeTab('Programaci\u00f3n')
                    }}
                  >
                    Ver programaci&oacute;n
                  </button>
                ) : (
                  <button
                    type="button"
                    className="gestion-desactivar"
                    disabled={busy || impactLoading || !retirementImpact || retirementImpact.bloqueado}
                    onClick={() => void confirmRetirement()}
                  >
                    {busy ? 'Procesando...' : 'Confirmar desactivaci\u00f3n'}
                  </button>
                )}
              </div>
            </div>
          </Modal>
        )}

        {edit && def && (
          <Modal
            title={
              tab === 'Rutas'
                ? 'Editar ruta'
                : tab === 'Buses'
                  ? 'Editar bus'
                  : 'Editar conductor'
            }
            busy={busy}
            close={closeEdit}
          >
            <form
              className="stack"
              noValidate
                onChange={() => setEditErrors({})}
                onSubmit={(e) => saveCatalog(e, edit)}
            >
              {error && <Notice>{error}</Notice>}

              {catalogFields(edit)}

              {(tab === 'Rutas' || tab === 'Buses') && (
                <SubidaImagen
                  tipo={tab === 'Rutas' ? 'destino' : 'bus'}
                  id={Number(edit[def[1]])}
                  token={token}
                  imagenPublicId={
                    typeof edit.imagen_public_id === 'string'
                      ? edit.imagen_public_id
                      : null
                  }
                  imagenUrl={
                    typeof edit.imagen_url === 'string'
                      ? edit.imagen_url
                      : null
                  }
                  alt={
                    tab === 'Rutas'
                      ? `Imagen de destino ${String(edit.destino)}`
                      : `Imagen del bus ${String(edit.placa)}`
                  }
                  onSaved={(imagen) => {
                    setEdit((current) => current ? {
                      ...current,
                      imagen_public_id: imagen.imagen_public_id ?? '',
                      imagen_url: imagen.imagen_url ?? '',
                    } : current)
                    V((n) => n + 1)
                  }}
                />
              )}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={closeEdit}
                >
                  Cancelar
                </button>

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Save size={17} />

                  {busy
                    ? 'Guardando…'
                    : 'Guardar cambios'}
                </button>
              </div>
            </form>
          </Modal>
        )}

        {/* Ventana emergente de reasignación */}

        {edit && tab === 'Programación' && (
          <Modal
            title="Reasignar viaje"
            busy={busy}
            close={closeEdit}
          >
            <form
              className="stack"
              noValidate
                onChange={() => setEditErrors({})}
                onSubmit={(e) => saveTrip(e, edit)}
            >
              {error && <Notice>{error}</Notice>}

              {tripFields(edit)}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={closeEdit}
                >
                  Cancelar
                </button>

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Save size={17} />
                  Guardar cambios
                </button>
              </div>
            </form>
          </Modal>
        )}

      </div>
    </main>
  )
} + Number(seat.recargo || 0).toLocaleString('es-CO')}</small>
                                    </button>
                                  ))}
                                </div>
                                <span className="bus-seat-row-label">F{rowIndex + 1}</span>
                                <div className="bus-seat-pair">
                                  {row.slice(2, 4).map((seat) => (
                                    <button
                                      type="button"
                                      key={seat.id_silla}
                                      className={'bus-seat ' + (Number(seat.id_silla) === selectedSeatId ? 'is-selected' : seat.categoria === 'ESTANDAR' ? 'is-standard' : 'is-premium')}
                                      onClick={() => updateSelection(seat)}
                                      aria-pressed={Number(seat.id_silla) === selectedSeatId}
                                    >
                                      <strong>{String(seat.numero_silla).padStart(2, '0')}</strong>
                                      <small>{seat.categoria === 'ESTANDAR' ? 'Base' : '+

            {/* Programación de viajes */}

            {tab === 'Programación' && (
              <form
                key={'viaje-' + rev}
                className="card stack gestion-card"
                noValidate
                onChange={() => setCreateErrors({})}
                onSubmit={(e) => saveTrip(e)}
              >
                <h2>Programar viaje</h2>

                {tripFields()}

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Plus size={18} />
                  Programar viaje
                </button>
              </form>
            )}

            {/* Buscadores y filtros */}

            {canFilter && tab === 'Rutas' && (
              <section
                className="card gestion-filters gestion-rutas-filters"
                aria-label="Filtros de registros"
              >
                <span className="gestion-rutas-filter-label">
                  <Filter size={15} aria-hidden="true" />
                  FILTRAR
                </span>

                <span className="gestion-filter-search">
                  <Search size={16} aria-hidden="true" />
                  <input
                    type="search"
                    aria-label="Buscar origen o destino"
                    maxLength={100}
                    placeholder="Buscar origen o destino..."
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value)
                      P(1)
                    }}
                  />
                </span>

                <div className="gestion-rutas-status-tabs" role="group" aria-label="Filtrar por estado">
                  {[
                    { label: 'Todos', value: '' },
                    { label: 'Activo', value: 'ACTIVA' },
                    { label: 'Desactivado', value: 'INACTIVA' },
                  ].map((option) => (
                    <button
                      key={option.label}
                      type="button"
                      className={statusFilter === option.value ? 'is-active' : ''}
                      aria-pressed={statusFilter === option.value}
                      onClick={() => { setStatusFilter(option.value); P(1) }}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>

                <button type="button" className="gestion-filter-refresh" onClick={() => V((n) => n + 1)} disabled={busy} aria-busy={busy} aria-label="Actualizar rutas" title="Actualizar rutas">
                  <RotateCcw size={16} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                </button>

                <button
                  type="button"
                  className="gestion-rutas-clear"
                  disabled={busy || (!search && !statusFilter)}
                  aria-busy={busy}
                  aria-label="Restablecer filtros"
                  title="Restablecer filtros"
                  onClick={() => {
                    setSearch('')
                    setStatusFilter('')
                    P(1)
                    V((n) => n + 1)
                  }}
                >
                  <RotateCcw size={17} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                </button>
              </section>
            )}

            {canFilter && tab !== 'Rutas' && (
              <section
                className="card gestion-filters"
                aria-label="Filtros de registros"
              >
                <div className="gestion-filters-heading">
                  <h3>
                    <SlidersHorizontal
                      size={18}
                      aria-hidden="true"
                    />

                    Buscar y filtrar registros
                  </h3>

                  <small aria-live="polite">
                    {`${rows.length} de ${totalRecords} registros`}
                  </small>
                  <button type="button" className="gestion-filter-refresh" onClick={() => V((n) => n + 1)} disabled={busy} aria-busy={busy} aria-label="Actualizar registros" title="Actualizar registros">
                    <RotateCcw size={16} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                  </button>
                </div>

                <div className="gestion-filters-fields">
                  <label>
                    Buscar

                    <span className="gestion-filter-search">
                      <Search size={18} aria-hidden="true" />

                      <input
                        type="search"
                        maxLength={100}
                        placeholder={
                          tab === 'Rutas'
                            ? 'Buscar origen o destino...'
                            : tab === 'Buses'
                              ? 'Buscar placa o modelo...'
                              : tab === 'Conductores'
                                ? 'Buscar nombre o documento...'
                                : 'Buscar viaje...'
                        }
                        value={search}
                        onChange={(e) => {
                          setSearch(e.target.value)
                          P(1)
                        }}
                      />
                    </span>
                  </label>

                  <label>
                    Estado

                    <select
                      value={statusFilter}
                      onChange={(e) => {
                        setStatusFilter(e.target.value)
                        P(1)
                      }}
                    >
                      <option value="">
                        Todos los estados
                      </option>

                      {statusOptions.map((status) => (
                        <option key={status} value={status}>
                          {status.replace(/_/g, ' ')}
                        </option>
                      ))}
                    </select>
                  </label>

                  {tab === 'Buses' && (
                    <label>
                      Capacidad
                      <select value={capacityFilter} onChange={(e) => { setCapacityFilter(e.target.value); P(1) }}>
                        <option value="">Todas</option>
                        {busCapacityOptions.map((value) => <option key={value} value={String(value)}>{value} sillas</option>)}
                      </select>
                    </label>
                  )}

                  <button
                    type="button"
                    className="secondary"
                    disabled={!search && !statusFilter && !capacityFilter}
                    onClick={() => {
                      setSearch('')
                      setStatusFilter('')
                      setCapacityFilter('')
                      P(1)
                    }}
                  >
                    <X size={16} aria-hidden="true" />
                    Limpiar filtros
                  </button>
                </div>
              </section>
            )}

            {/* Tabla de registros */}

            {busy && filteredRows.length === 0 ? (
              tab === 'Buses' ? <BusCardSkeleton /> : <TableSkeleton columns={tab === 'Rutas' ? 8 : tab === 'Conductores' ? 6 : 7} />
            ) : filteredRows.length > 0 ? (
              tab === 'Buses' ? (
                <section className="bus-card-grid" aria-label="Flota de buses">
                  {visibleRows.map((item, index) => (
                    <article className="bus-fleet-card" key={item.id_bus}>
                      <div className="bus-fleet-card-top">
                        <div className="bus-fleet-identity"><strong>{item.placa}</strong><span>#{offset + index + 1}</span></div>
                        <span className={'bus-fleet-status ' + (item.estado === 'DISPONIBLE' ? 'is-available' : item.estado === 'EN_SERVICIO' ? 'is-service' : 'is-disabled')}>
                          {item.estado === 'DISPONIBLE' ? 'DISPONIBLE' : item.estado === 'EN_SERVICIO' ? 'EN SERVICIO' : 'EN MANTENIMIENTO'}
                        </span>
                      </div>
                      <div className="bus-fleet-data"><span>Modelo</span><strong>{item.modelo}</strong></div>
                      <div className="bus-fleet-data"><span>Capacidad</span><strong>{item.capacidad} sillas</strong></div>
                      <div className="bus-fleet-actions">
                        <button type="button" className="bus-seats-button" disabled={busy} onClick={() => S(Number(item.id_bus))}><Armchair size={15} /> Sillas</button>
                        <div>
                          <button type="button" className="gestion-rutas-icon-btn" aria-label={'Ver bus ' + item.placa} title="Ver detalles" disabled={busy} onClick={() => setBusDetail(item)}><Eye size={16} /></button>
                          <button type="button" className="gestion-edit" disabled={busy} onClick={() => openEdit(item)}><Pencil size={15} /> Editar</button>
                        </div>
                      </div>
                    </article>
                  ))}
                </section>
              ) : (
              <div className={tab === 'Rutas' ? 'card gestion-rutas-table-card' : ''}>
                {tab === 'Rutas' && (
                  <div className="gestion-rutas-table-head">
                    <div className="gestion-rutas-table-title">
                      <h2>Listado de rutas</h2>
                    </div>
                    <span className="gestion-rutas-page-meta">
                      Página {currentPage} de {Math.max(1, totalPages)}
                    </span>
                  </div>
                )}

                <div className={tab === 'Rutas' ? 'table-scroll gestion-table gestion-table--rutas' : 'table-scroll gestion-table'}>
                  <table>
                    <caption className={tab === 'Rutas' ? 'gestion-sr-only' : undefined}>
                      {tab} · {filteredRows.length} registros
                    </caption>

                    <thead>
                      <tr>
                        {visibleColumns.map((k) => (
                          <th key={k}>
                            {tab === 'Rutas' && k === 'id_ruta'
                              ? 'ID'
                              : tab === 'Rutas' && k === 'distancia_km'
                                ? 'Distancia'
                                : tab === 'Rutas' && k === 'duracion_estimada_min'
                                  ? 'Duración'
                                  : etiqueta(k)}
                          </th>
                        ))}

                        {(def || sched) && (
                          <th>Acciones</th>
                        )}
                      </tr>
                    </thead>

                    <tbody>
                      {visibleRows.map((r, i) => (
                        <tr
                          key={def ? r[def[1]] : r.id_viaje ?? i}
                        >
                          {visibleColumns.map((k) => (
                            <td key={k}>
                              {renderCell(k, r[k], r)}
                            </td>
                          ))}

                          {def && (
                            <td>
                              <div className={tab === 'Rutas' ? 'gestion-actions gestion-actions--rutas' : 'gestion-actions'}>
                                {tab === 'Rutas' ? (
                                  <>
                                    <button
                                      type="button"
                                      disabled={busy}
                                      className="gestion-rutas-icon-btn"
                                      aria-label="Ver historial de la ruta"
                                      title="Ver historial"
                                      onClick={() => setHistoryRoute(r)}
                                    >
                                      <Eye size={15} aria-hidden="true" />
                                    </button>
                                    <button
                                      type="button"
                                      className="gestion-edit gestion-rutas-edit-btn"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={14} aria-hidden="true" />
                                      Editar
                                    </button>
                                  </>
                                ) : (
                                  <>
                                    <button
                                      type="button"
                                      className="gestion-edit"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={15} />
                                      Editar
                                    </button>

                                    <button
                                      type="button"
                                      disabled={busy}
                                      className={
                                        ((tab === 'Conductores' && r.estado === 'INACTIVO') ||
                                        (tab === 'Buses' && r.estado === 'EN_MANTENIMIENTO'))
                                          ? 'gestion-activar'
                                          : 'gestion-desactivar'
                                      }
                                      onClick={() => toggleStatus(r)}
                                    >
                                      <Power size={15} />

                                      {((tab === 'Conductores' && r.estado === 'INACTIVO') ||
                                        (tab === 'Buses' && r.estado === 'EN_MANTENIMIENTO'))
                                        ? 'Activar'
                                        : 'Desactivar'}
                                    </button>

                                    {tab === 'Buses' && (
                                      <button
                                        type="button"
                                        className="gestion-edit"
                                        disabled={busy}
                                        onClick={() =>
                                          S(Number(r.id_bus))
                                        }
                                      >
                                        <Armchair size={15} />
                                        Sillas
                                      </button>
                                    )}
                                  </>
                                )}
                              </div>
                            </td>
                          )}

                        {sched && (
                          <td>
                            <div className="gestion-actions">

                              {tab === 'Despachos' ? (
                                (r.estado === 'PROGRAMADO' ||
                                  r.estado === 'EN_CURSO') && (
                                  <button
                                    className="gestion-edit"
                                    disabled={busy}
                                    onClick={() =>
                                      void save(
                                        '/programacion/viajes/' +
                                          r.id_viaje +
                                          '/despacho?estado=' +
                                          (r.estado ===
                                          'PROGRAMADO'
                                            ? 'EN_CURSO'
                                            : 'FINALIZADO'),
                                        'PATCH',
                                      )
                                    }
                                  >
                                    {r.estado === 'PROGRAMADO'
                                      ? 'Registrar salida'
                                      : 'Finalizar'}
                                  </button>
                                )
                              ) : (
                                r.estado === 'PROGRAMADO' && (
                                  <>
                                    <button
                                      className="gestion-edit"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={15} />
                                      Reasignar
                                    </button>

                                    <button
                                      className="gestion-desactivar"
                                      disabled={busy}
                                      onClick={() => {
                                        if (
                                          window.confirm(
                                            '¿Cancelar este viaje?',
                                          )
                                        ) {
                                          void save(
                                            '/programacion/viajes/' +
                                              r.id_viaje +
                                              '/cancelar',
                                            'PATCH',
                                          )
                                        }
                                      }}
                                    >
                                      Cancelar viaje
                                    </button>
                                    {error && failedTripId === String(r.id_viaje) && (
                                      <Notice>{error}</Notice>
                                    )}
                                  </>
                                )
                              )}
                            </div>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {tab === 'Rutas' && (visibleRows.length > 0 || currentPage > 1) && (
                <div className="gestion-rutas-table-footer">
                  <span className="gestion-rutas-showing" aria-live="polite">
                    Mostrando {offset + 1}–{offset + visibleRows.length} de {totalRecords} rutas
                  </span>
                  <Pagination
                    page={currentPage}
                    pages={Math.max(1, totalPages)}
                    onChange={(next) => P(next)}
                    label="Paginación de rutas"
                  />
                </div>
              )}
              </div>
              )
            ) : (
              !busy && (
                <Empty
                  title={
                    canFilter && (search || statusFilter)
                      ? 'Sin resultados'
                      : 'Sin registros'
                  }
                >
                  {canFilter && (search || statusFilter)
                    ? 'No se encontraron registros con estos filtros.'
                    : 'Los movimientos aparecerán aquí.'}
                </Empty>
              )
            )}

            {/* Paginación */}

            {tab !== 'Rutas' && (visibleRows.length > 0 || currentPage > 1 || (tab === 'Buses' && totalRecords > 0)) && (
              <nav
                className="clientes-pagination"
                aria-label="Paginacion de registros"
              >
                {tab !== 'Buses' && (
                  <button
                    type="button"
                    className="gestion-secondary"
                    disabled={currentPage <= 1 || busy}
                    onClick={() => P(currentPage - 1)}
                  >
                    Anterior
                  </button>
                )}

                <span aria-live="polite">
                  {visibleRows.length > 0
                    ? `Mostrando ${offset + 1}-${offset + visibleRows.length}`
                    : 'Sin registros'}
                  {canFilter && ` de ${totalRecords}`}
                  {' | Página '}{currentPage}
                  {canFilter && ` de ${totalPages}`}
                </span>

                {tab === 'Buses' ? (
                  <Pagination page={currentPage} pages={Math.max(1, totalPages)} onChange={P} label="Paginación de buses" />
                ) : (
                  <button
                    type="button"
                    className="gestion-secondary"
                    disabled={!hasNext || busy}
                    onClick={() => P(currentPage + 1)}
                  >
                    Siguiente
                  </button>
                )}
              </nav>
            )}
          </>
        )}

        {/* Ventana emergente de edición */}

        {busDetail && tab === 'Buses' && (
          <Modal title={'Bus ' + String(busDetail.placa)} busy={false} close={() => setBusDetail(null)}>
            <div className="bus-detail-grid">
              <div><span>Placa</span><strong>{busDetail.placa}</strong></div>
              <div><span>Modelo</span><strong>{busDetail.modelo}</strong></div>
              <div><span>Capacidad</span><strong>{busDetail.capacidad} sillas</strong></div>
              <div><span>Estado</span><strong>{String(busDetail.estado).replace(/_/g, ' ')}</strong></div>
            </div>
            <div className="gestion-modal-actions"><button type="button" className="gestion-secondary" onClick={() => setBusDetail(null)}>Cerrar</button></div>
          </Modal>
        )}

        {historyRoute && (
          <Modal
            title={`Historial de ruta · #${historyRoute.id_ruta}`}
            busy={false}
            close={() => setHistoryRoute(null)}
          >
            <div className="stack gestion-route-history">
              <div className="gestion-route-history-summary">
                <div>
                  <small>Trayecto</small>
                  <strong>{historyRoute.origen} — {historyRoute.destino}</strong>
                </div>
                <div>
                  <small>Distancia / Duración</small>
                  <strong>{historyRoute.distancia_km} km · {historyRoute.duracion_estimada_min} min</strong>
                </div>
                <div>
                  <small>Precio base</small>
                  <strong>{money(Number(historyRoute.precio_base))}</strong>
                </div>
                <div>
                  <small>Estado actual</small>
                  <strong>{historyRoute.estado === 'ACTIVA' ? 'ACTIVO' : 'DESACTIVADO'}</strong>
                </div>
              </div>

              <div className="gestion-route-history-impact">
                <strong>Actividad operativa</strong>
                {historyLoading ? (
                  <p>Consultando viajes y tiquetes asociados…</p>
                ) : historyImpact ? (
                  <p>
                    {historyImpact.viajes} viajes programados · {historyImpact.tiquetes} tiquetes asociados
                  </p>
                ) : (
                  <p>Sin datos operativos adicionales disponibles.</p>
                )}
              </div>

              <div className="gestion-route-history-timeline">
                <strong>Registro de creación y modificaciones</strong>
                <ul>
                  {(routeHistoryLog[String(historyRoute.id_ruta)] ?? []).map((entry, idx) => (
                    <li key={idx}>
                      <span>{entry.action}</span>
                      <small>{entry.detail} · {entry.at}</small>
                    </li>
                  ))}
                  {historyRoute.actualizado_en && (
                    <li>
                      <span>Última modificación registrada</span>
                      <small>{String(historyRoute.actualizado_en)}</small>
                    </li>
                  )}
                  <li>
                    <span>Creación en catálogo</span>
                    <small>
                      {historyRoute.creado_en
                        ? String(historyRoute.creado_en)
                        : `Ruta #${historyRoute.id_ruta} registrada en el catálogo de ViajaYa`}
                    </small>
                  </li>
                </ul>
              </div>
            </div>
          </Modal>
        )}

        {retirement && (
          <Modal
            title={retirementConflict
              ? 'Operaci\u00f3n bloqueada'
              : 'Confirmar desactivaci\u00f3n'}
            busy={busy}
            close={() => {
              if (!lock.current) setRetirement(null)
            }}
          >
            <div className="stack">
              <h3>{retirement.name}</h3>

              {impactLoading && (
                <p role="status">Consultando viajes y tiquetes asociados...</p>
              )}

              {impactError && (
                <p role="alert">{impactError}</p>
              )}

              {retirementImpact && (
                <div className="stack" aria-live="polite">
                  <p>Viajes afectados: <strong>{retirementImpact.viajes}</strong></p>
                  <p>Tiquetes asociados: <strong>{retirementImpact.tiquetes}</strong></p>
                </div>
              )}


              {retirementConflict ? (
                <div role="alert">
                  <Notice>{retirementError}</Notice>
                  <p>
                    Revisa los viajes asociados y resuelve
                    las restricciones indicadas por el servidor
                    antes de intentar retirar este registro.
                  </p>
                </div>
              ) : (
                <>
                  <Notice>
                    Desactivar este {retirement.resource} puede
                    afectar viajes programados y tiquetes vendidos.
                  </Notice>

                  <p>
                    El servidor debe validar las restricciones
                    antes de completar la operaci&oacute;n.
                  </p>

                  {retirementError && (
                    <div role="alert">
                      <Notice>{retirementError}</Notice>
                    </div>
                  )}
                </>
              )}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={() => setRetirement(null)}
                >
                  {retirementConflict ? 'Cerrar' : 'Cancelar'}
                </button>

                {retirementConflict ? (
                  <button
                    type="button"
                    className="gestion-primary"
                    disabled={busy}
                    onClick={() => {
                      setRetirement(null)
                      changeTab('Programaci\u00f3n')
                    }}
                  >
                    Ver programaci&oacute;n
                  </button>
                ) : (
                  <button
                    type="button"
                    className="gestion-desactivar"
                    disabled={busy || impactLoading || !retirementImpact || retirementImpact.bloqueado}
                    onClick={() => void confirmRetirement()}
                  >
                    {busy ? 'Procesando...' : 'Confirmar desactivaci\u00f3n'}
                  </button>
                )}
              </div>
            </div>
          </Modal>
        )}

        {edit && def && (
          <Modal
            title={
              tab === 'Rutas'
                ? 'Editar ruta'
                : tab === 'Buses'
                  ? 'Editar bus'
                  : 'Editar conductor'
            }
            busy={busy}
            close={closeEdit}
          >
            <form
              className="stack"
              noValidate
                onChange={() => setEditErrors({})}
                onSubmit={(e) => saveCatalog(e, edit)}
            >
              {error && <Notice>{error}</Notice>}

              {catalogFields(edit)}

              {(tab === 'Rutas' || tab === 'Buses') && (
                <SubidaImagen
                  tipo={tab === 'Rutas' ? 'destino' : 'bus'}
                  id={Number(edit[def[1]])}
                  token={token}
                  imagenPublicId={
                    typeof edit.imagen_public_id === 'string'
                      ? edit.imagen_public_id
                      : null
                  }
                  imagenUrl={
                    typeof edit.imagen_url === 'string'
                      ? edit.imagen_url
                      : null
                  }
                  alt={
                    tab === 'Rutas'
                      ? `Imagen de destino ${String(edit.destino)}`
                      : `Imagen del bus ${String(edit.placa)}`
                  }
                  onSaved={(imagen) => {
                    setEdit((current) => current ? {
                      ...current,
                      imagen_public_id: imagen.imagen_public_id ?? '',
                      imagen_url: imagen.imagen_url ?? '',
                    } : current)
                    V((n) => n + 1)
                  }}
                />
              )}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={closeEdit}
                >
                  Cancelar
                </button>

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Save size={17} />

                  {busy
                    ? 'Guardando…'
                    : 'Guardar cambios'}
                </button>
              </div>
            </form>
          </Modal>
        )}

        {/* Ventana emergente de reasignación */}

        {edit && tab === 'Programación' && (
          <Modal
            title="Reasignar viaje"
            busy={busy}
            close={closeEdit}
          >
            <form
              className="stack"
              noValidate
                onChange={() => setEditErrors({})}
                onSubmit={(e) => saveTrip(e, edit)}
            >
              {error && <Notice>{error}</Notice>}

              {tripFields(edit)}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={closeEdit}
                >
                  Cancelar
                </button>

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Save size={17} />
                  Guardar cambios
                </button>
              </div>
            </form>
          </Modal>
        )}

      </div>
    </main>
  )
} + Number(seat.recargo || 0).toLocaleString('es-CO')}</small>
                                    </button>
                                  ))}
                                </div>
                              </div>
                            )
                          })}
                        </div>
                      </section>
                      <aside className="bus-seat-editor">
                        <span className="bus-seat-editor-kicker">EDICIÓN RÁPIDA</span>
                        <h3>Silla {String(selectedNumber).padStart(2, '0')}</h3>
                        <p>Fila {selectedRow} · {selectedNumber ? selectedNumber % 4 === 1 ? 'Ventana izq.' : selectedNumber % 4 === 2 ? 'Pasillo izq.' : selectedNumber % 4 === 3 ? 'Pasillo der.' : 'Ventana der.' : 'Selecciona una silla'}</p>
                        <label className="bus-seat-field-label">Categoría</label>
                        <div className="bus-seat-category-control">
                          {[
                            { value: 'ESTANDAR', label: 'Estándar' },
                            { value: 'PREFERENCIAL', label: 'Premium' },
                            { value: 'VIP', label: 'VIP' },
                          ].map((option) => (
                            <button type="button" key={option.value} className={seatCategory === option.value ? 'is-active' : ''} onClick={() => { setSeatCategory(option.value); if (option.value === 'ESTANDAR') setSeatSurcharge('0'); else if (Number(seatSurcharge) <= 0) setSeatSurcharge('6000') }}>
                              {option.label}
                            </button>
                          ))}
                        </div>
                        <label className="bus-seat-field-label" htmlFor="bus-seat-surcharge">Recargo adicional</label>
                        <div className="bus-seat-money-input">
                          <span>$</span>
                          <input id="bus-seat-surcharge" type="number" min="0" max="99999999.99" step="1" value={seatSurcharge} onChange={(event) => setSeatSurcharge(event.target.value)} />
                          <span>COP</span>
                        </div>
                        <span className="bus-seat-field-label">Aplicar cambios a</span>
                        <div className="bus-seat-apply-control">
                          <button type="button" className={!applySeatRow ? 'is-active' : ''} onClick={() => setApplySeatRow(false)}>Solo esta silla</button>
                          <button type="button" className={applySeatRow ? 'is-active' : ''} onClick={() => setApplySeatRow(true)}>Toda la fila</button>
                        </div>
                        <button type="button" className="bus-seat-save" disabled={seatSaving || !selectedSeat} onClick={() => void saveSeatConfiguration()}>
                          {seatSaving ? 'Guardando configuración…' : 'Guardar configuración'}
                        </button>
                      </aside>
                    </div>
                  )
                })()}
              </Modal>
            )}

            {/* Programación de viajes */}

            {tab === 'Programación' && (
              <form
                key={'viaje-' + rev}
                className="card stack gestion-card"
                noValidate
                onChange={() => setCreateErrors({})}
                onSubmit={(e) => saveTrip(e)}
              >
                <h2>Programar viaje</h2>

                {tripFields()}

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Plus size={18} />
                  Programar viaje
                </button>
              </form>
            )}

            {/* Buscadores y filtros */}

            {canFilter && tab === 'Rutas' && (
              <section
                className="card gestion-filters gestion-rutas-filters"
                aria-label="Filtros de registros"
              >
                <span className="gestion-rutas-filter-label">
                  <Filter size={15} aria-hidden="true" />
                  FILTRAR
                </span>

                <span className="gestion-filter-search">
                  <Search size={16} aria-hidden="true" />
                  <input
                    type="search"
                    aria-label="Buscar origen o destino"
                    maxLength={100}
                    placeholder="Buscar origen o destino..."
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value)
                      P(1)
                    }}
                  />
                </span>

                <div className="gestion-rutas-status-tabs" role="group" aria-label="Filtrar por estado">
                  {[
                    { label: 'Todos', value: '' },
                    { label: 'Activo', value: 'ACTIVA' },
                    { label: 'Desactivado', value: 'INACTIVA' },
                  ].map((option) => (
                    <button
                      key={option.label}
                      type="button"
                      className={statusFilter === option.value ? 'is-active' : ''}
                      aria-pressed={statusFilter === option.value}
                      onClick={() => { setStatusFilter(option.value); P(1) }}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>

                <button type="button" className="gestion-filter-refresh" onClick={() => V((n) => n + 1)} disabled={busy} aria-busy={busy} aria-label="Actualizar rutas" title="Actualizar rutas">
                  <RotateCcw size={16} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                </button>

                <button
                  type="button"
                  className="gestion-rutas-clear"
                  disabled={busy || (!search && !statusFilter)}
                  aria-busy={busy}
                  aria-label="Restablecer filtros"
                  title="Restablecer filtros"
                  onClick={() => {
                    setSearch('')
                    setStatusFilter('')
                    P(1)
                    V((n) => n + 1)
                  }}
                >
                  <RotateCcw size={17} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                </button>
              </section>
            )}

            {canFilter && tab !== 'Rutas' && (
              <section
                className="card gestion-filters"
                aria-label="Filtros de registros"
              >
                <div className="gestion-filters-heading">
                  <h3>
                    <SlidersHorizontal
                      size={18}
                      aria-hidden="true"
                    />

                    Buscar y filtrar registros
                  </h3>

                  <small aria-live="polite">
                    {`${rows.length} de ${totalRecords} registros`}
                  </small>
                  <button type="button" className="gestion-filter-refresh" onClick={() => V((n) => n + 1)} disabled={busy} aria-busy={busy} aria-label="Actualizar registros" title="Actualizar registros">
                    <RotateCcw size={16} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
                  </button>
                </div>

                <div className="gestion-filters-fields">
                  <label>
                    Buscar

                    <span className="gestion-filter-search">
                      <Search size={18} aria-hidden="true" />

                      <input
                        type="search"
                        maxLength={100}
                        placeholder={
                          tab === 'Rutas'
                            ? 'Buscar origen o destino...'
                            : tab === 'Buses'
                              ? 'Buscar placa o modelo...'
                              : tab === 'Conductores'
                                ? 'Buscar nombre o documento...'
                                : 'Buscar viaje...'
                        }
                        value={search}
                        onChange={(e) => {
                          setSearch(e.target.value)
                          P(1)
                        }}
                      />
                    </span>
                  </label>

                  <label>
                    Estado

                    <select
                      value={statusFilter}
                      onChange={(e) => {
                        setStatusFilter(e.target.value)
                        P(1)
                      }}
                    >
                      <option value="">
                        Todos los estados
                      </option>

                      {statusOptions.map((status) => (
                        <option key={status} value={status}>
                          {status.replace(/_/g, ' ')}
                        </option>
                      ))}
                    </select>
                  </label>

                  {tab === 'Buses' && (
                    <label>
                      Capacidad
                      <select value={capacityFilter} onChange={(e) => { setCapacityFilter(e.target.value); P(1) }}>
                        <option value="">Todas</option>
                        {busCapacityOptions.map((value) => <option key={value} value={String(value)}>{value} sillas</option>)}
                      </select>
                    </label>
                  )}

                  <button
                    type="button"
                    className="secondary"
                    disabled={!search && !statusFilter && !capacityFilter}
                    onClick={() => {
                      setSearch('')
                      setStatusFilter('')
                      setCapacityFilter('')
                      P(1)
                    }}
                  >
                    <X size={16} aria-hidden="true" />
                    Limpiar filtros
                  </button>
                </div>
              </section>
            )}

            {/* Tabla de registros */}

            {busy && filteredRows.length === 0 ? (
              tab === 'Buses' ? <BusCardSkeleton /> : <TableSkeleton columns={tab === 'Rutas' ? 8 : tab === 'Conductores' ? 6 : 7} />
            ) : filteredRows.length > 0 ? (
              tab === 'Buses' ? (
                <section className="bus-card-grid" aria-label="Flota de buses">
                  {visibleRows.map((item, index) => (
                    <article className="bus-fleet-card" key={item.id_bus}>
                      <div className="bus-fleet-card-top">
                        <div className="bus-fleet-identity"><strong>{item.placa}</strong><span>#{offset + index + 1}</span></div>
                        <span className={'bus-fleet-status ' + (item.estado === 'DISPONIBLE' ? 'is-available' : item.estado === 'EN_SERVICIO' ? 'is-service' : 'is-disabled')}>
                          {item.estado === 'DISPONIBLE' ? 'DISPONIBLE' : item.estado === 'EN_SERVICIO' ? 'EN SERVICIO' : 'EN MANTENIMIENTO'}
                        </span>
                      </div>
                      <div className="bus-fleet-data"><span>Modelo</span><strong>{item.modelo}</strong></div>
                      <div className="bus-fleet-data"><span>Capacidad</span><strong>{item.capacidad} sillas</strong></div>
                      <div className="bus-fleet-actions">
                        <button type="button" className="bus-seats-button" disabled={busy} onClick={() => S(Number(item.id_bus))}><Armchair size={15} /> Sillas</button>
                        <div>
                          <button type="button" className="gestion-rutas-icon-btn" aria-label={'Ver bus ' + item.placa} title="Ver detalles" disabled={busy} onClick={() => setBusDetail(item)}><Eye size={16} /></button>
                          <button type="button" className="gestion-edit" disabled={busy} onClick={() => openEdit(item)}><Pencil size={15} /> Editar</button>
                        </div>
                      </div>
                    </article>
                  ))}
                </section>
              ) : (
              <div className={tab === 'Rutas' ? 'card gestion-rutas-table-card' : ''}>
                {tab === 'Rutas' && (
                  <div className="gestion-rutas-table-head">
                    <div className="gestion-rutas-table-title">
                      <h2>Listado de rutas</h2>
                    </div>
                    <span className="gestion-rutas-page-meta">
                      Página {currentPage} de {Math.max(1, totalPages)}
                    </span>
                  </div>
                )}

                <div className={tab === 'Rutas' ? 'table-scroll gestion-table gestion-table--rutas' : 'table-scroll gestion-table'}>
                  <table>
                    <caption className={tab === 'Rutas' ? 'gestion-sr-only' : undefined}>
                      {tab} · {filteredRows.length} registros
                    </caption>

                    <thead>
                      <tr>
                        {visibleColumns.map((k) => (
                          <th key={k}>
                            {tab === 'Rutas' && k === 'id_ruta'
                              ? 'ID'
                              : tab === 'Rutas' && k === 'distancia_km'
                                ? 'Distancia'
                                : tab === 'Rutas' && k === 'duracion_estimada_min'
                                  ? 'Duración'
                                  : etiqueta(k)}
                          </th>
                        ))}

                        {(def || sched) && (
                          <th>Acciones</th>
                        )}
                      </tr>
                    </thead>

                    <tbody>
                      {visibleRows.map((r, i) => (
                        <tr
                          key={def ? r[def[1]] : r.id_viaje ?? i}
                        >
                          {visibleColumns.map((k) => (
                            <td key={k}>
                              {renderCell(k, r[k], r)}
                            </td>
                          ))}

                          {def && (
                            <td>
                              <div className={tab === 'Rutas' ? 'gestion-actions gestion-actions--rutas' : 'gestion-actions'}>
                                {tab === 'Rutas' ? (
                                  <>
                                    <button
                                      type="button"
                                      disabled={busy}
                                      className="gestion-rutas-icon-btn"
                                      aria-label="Ver historial de la ruta"
                                      title="Ver historial"
                                      onClick={() => setHistoryRoute(r)}
                                    >
                                      <Eye size={15} aria-hidden="true" />
                                    </button>
                                    <button
                                      type="button"
                                      className="gestion-edit gestion-rutas-edit-btn"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={14} aria-hidden="true" />
                                      Editar
                                    </button>
                                  </>
                                ) : (
                                  <>
                                    <button
                                      type="button"
                                      className="gestion-edit"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={15} />
                                      Editar
                                    </button>

                                    <button
                                      type="button"
                                      disabled={busy}
                                      className={
                                        ((tab === 'Conductores' && r.estado === 'INACTIVO') ||
                                        (tab === 'Buses' && r.estado === 'EN_MANTENIMIENTO'))
                                          ? 'gestion-activar'
                                          : 'gestion-desactivar'
                                      }
                                      onClick={() => toggleStatus(r)}
                                    >
                                      <Power size={15} />

                                      {((tab === 'Conductores' && r.estado === 'INACTIVO') ||
                                        (tab === 'Buses' && r.estado === 'EN_MANTENIMIENTO'))
                                        ? 'Activar'
                                        : 'Desactivar'}
                                    </button>

                                    {tab === 'Buses' && (
                                      <button
                                        type="button"
                                        className="gestion-edit"
                                        disabled={busy}
                                        onClick={() =>
                                          S(Number(r.id_bus))
                                        }
                                      >
                                        <Armchair size={15} />
                                        Sillas
                                      </button>
                                    )}
                                  </>
                                )}
                              </div>
                            </td>
                          )}

                        {sched && (
                          <td>
                            <div className="gestion-actions">

                              {tab === 'Despachos' ? (
                                (r.estado === 'PROGRAMADO' ||
                                  r.estado === 'EN_CURSO') && (
                                  <button
                                    className="gestion-edit"
                                    disabled={busy}
                                    onClick={() =>
                                      void save(
                                        '/programacion/viajes/' +
                                          r.id_viaje +
                                          '/despacho?estado=' +
                                          (r.estado ===
                                          'PROGRAMADO'
                                            ? 'EN_CURSO'
                                            : 'FINALIZADO'),
                                        'PATCH',
                                      )
                                    }
                                  >
                                    {r.estado === 'PROGRAMADO'
                                      ? 'Registrar salida'
                                      : 'Finalizar'}
                                  </button>
                                )
                              ) : (
                                r.estado === 'PROGRAMADO' && (
                                  <>
                                    <button
                                      className="gestion-edit"
                                      disabled={busy}
                                      onClick={() => openEdit(r)}
                                    >
                                      <Pencil size={15} />
                                      Reasignar
                                    </button>

                                    <button
                                      className="gestion-desactivar"
                                      disabled={busy}
                                      onClick={() => {
                                        if (
                                          window.confirm(
                                            '¿Cancelar este viaje?',
                                          )
                                        ) {
                                          void save(
                                            '/programacion/viajes/' +
                                              r.id_viaje +
                                              '/cancelar',
                                            'PATCH',
                                          )
                                        }
                                      }}
                                    >
                                      Cancelar viaje
                                    </button>
                                    {error && failedTripId === String(r.id_viaje) && (
                                      <Notice>{error}</Notice>
                                    )}
                                  </>
                                )
                              )}
                            </div>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {tab === 'Rutas' && (visibleRows.length > 0 || currentPage > 1) && (
                <div className="gestion-rutas-table-footer">
                  <span className="gestion-rutas-showing" aria-live="polite">
                    Mostrando {offset + 1}–{offset + visibleRows.length} de {totalRecords} rutas
                  </span>
                  <Pagination
                    page={currentPage}
                    pages={Math.max(1, totalPages)}
                    onChange={(next) => P(next)}
                    label="Paginación de rutas"
                  />
                </div>
              )}
              </div>
              )
            ) : (
              !busy && (
                <Empty
                  title={
                    canFilter && (search || statusFilter)
                      ? 'Sin resultados'
                      : 'Sin registros'
                  }
                >
                  {canFilter && (search || statusFilter)
                    ? 'No se encontraron registros con estos filtros.'
                    : 'Los movimientos aparecerán aquí.'}
                </Empty>
              )
            )}

            {/* Paginación */}

            {tab !== 'Rutas' && (visibleRows.length > 0 || currentPage > 1 || (tab === 'Buses' && totalRecords > 0)) && (
              <nav
                className="clientes-pagination"
                aria-label="Paginacion de registros"
              >
                {tab !== 'Buses' && (
                  <button
                    type="button"
                    className="gestion-secondary"
                    disabled={currentPage <= 1 || busy}
                    onClick={() => P(currentPage - 1)}
                  >
                    Anterior
                  </button>
                )}

                <span aria-live="polite">
                  {visibleRows.length > 0
                    ? `Mostrando ${offset + 1}-${offset + visibleRows.length}`
                    : 'Sin registros'}
                  {canFilter && ` de ${totalRecords}`}
                  {' | Página '}{currentPage}
                  {canFilter && ` de ${totalPages}`}
                </span>

                {tab === 'Buses' ? (
                  <Pagination page={currentPage} pages={Math.max(1, totalPages)} onChange={P} label="Paginación de buses" />
                ) : (
                  <button
                    type="button"
                    className="gestion-secondary"
                    disabled={!hasNext || busy}
                    onClick={() => P(currentPage + 1)}
                  >
                    Siguiente
                  </button>
                )}
              </nav>
            )}
          </>
        )}

        {/* Ventana emergente de edición */}

        {busDetail && tab === 'Buses' && (
          <Modal title={'Bus ' + String(busDetail.placa)} busy={false} close={() => setBusDetail(null)}>
            <div className="bus-detail-grid">
              <div><span>Placa</span><strong>{busDetail.placa}</strong></div>
              <div><span>Modelo</span><strong>{busDetail.modelo}</strong></div>
              <div><span>Capacidad</span><strong>{busDetail.capacidad} sillas</strong></div>
              <div><span>Estado</span><strong>{String(busDetail.estado).replace(/_/g, ' ')}</strong></div>
            </div>
            <div className="gestion-modal-actions"><button type="button" className="gestion-secondary" onClick={() => setBusDetail(null)}>Cerrar</button></div>
          </Modal>
        )}

        {historyRoute && (
          <Modal
            title={`Historial de ruta · #${historyRoute.id_ruta}`}
            busy={false}
            close={() => setHistoryRoute(null)}
          >
            <div className="stack gestion-route-history">
              <div className="gestion-route-history-summary">
                <div>
                  <small>Trayecto</small>
                  <strong>{historyRoute.origen} — {historyRoute.destino}</strong>
                </div>
                <div>
                  <small>Distancia / Duración</small>
                  <strong>{historyRoute.distancia_km} km · {historyRoute.duracion_estimada_min} min</strong>
                </div>
                <div>
                  <small>Precio base</small>
                  <strong>{money(Number(historyRoute.precio_base))}</strong>
                </div>
                <div>
                  <small>Estado actual</small>
                  <strong>{historyRoute.estado === 'ACTIVA' ? 'ACTIVO' : 'DESACTIVADO'}</strong>
                </div>
              </div>

              <div className="gestion-route-history-impact">
                <strong>Actividad operativa</strong>
                {historyLoading ? (
                  <p>Consultando viajes y tiquetes asociados…</p>
                ) : historyImpact ? (
                  <p>
                    {historyImpact.viajes} viajes programados · {historyImpact.tiquetes} tiquetes asociados
                  </p>
                ) : (
                  <p>Sin datos operativos adicionales disponibles.</p>
                )}
              </div>

              <div className="gestion-route-history-timeline">
                <strong>Registro de creación y modificaciones</strong>
                <ul>
                  {(routeHistoryLog[String(historyRoute.id_ruta)] ?? []).map((entry, idx) => (
                    <li key={idx}>
                      <span>{entry.action}</span>
                      <small>{entry.detail} · {entry.at}</small>
                    </li>
                  ))}
                  {historyRoute.actualizado_en && (
                    <li>
                      <span>Última modificación registrada</span>
                      <small>{String(historyRoute.actualizado_en)}</small>
                    </li>
                  )}
                  <li>
                    <span>Creación en catálogo</span>
                    <small>
                      {historyRoute.creado_en
                        ? String(historyRoute.creado_en)
                        : `Ruta #${historyRoute.id_ruta} registrada en el catálogo de ViajaYa`}
                    </small>
                  </li>
                </ul>
              </div>
            </div>
          </Modal>
        )}

        {retirement && (
          <Modal
            title={retirementConflict
              ? 'Operaci\u00f3n bloqueada'
              : 'Confirmar desactivaci\u00f3n'}
            busy={busy}
            close={() => {
              if (!lock.current) setRetirement(null)
            }}
          >
            <div className="stack">
              <h3>{retirement.name}</h3>

              {impactLoading && (
                <p role="status">Consultando viajes y tiquetes asociados...</p>
              )}

              {impactError && (
                <p role="alert">{impactError}</p>
              )}

              {retirementImpact && (
                <div className="stack" aria-live="polite">
                  <p>Viajes afectados: <strong>{retirementImpact.viajes}</strong></p>
                  <p>Tiquetes asociados: <strong>{retirementImpact.tiquetes}</strong></p>
                </div>
              )}


              {retirementConflict ? (
                <div role="alert">
                  <Notice>{retirementError}</Notice>
                  <p>
                    Revisa los viajes asociados y resuelve
                    las restricciones indicadas por el servidor
                    antes de intentar retirar este registro.
                  </p>
                </div>
              ) : (
                <>
                  <Notice>
                    Desactivar este {retirement.resource} puede
                    afectar viajes programados y tiquetes vendidos.
                  </Notice>

                  <p>
                    El servidor debe validar las restricciones
                    antes de completar la operaci&oacute;n.
                  </p>

                  {retirementError && (
                    <div role="alert">
                      <Notice>{retirementError}</Notice>
                    </div>
                  )}
                </>
              )}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={() => setRetirement(null)}
                >
                  {retirementConflict ? 'Cerrar' : 'Cancelar'}
                </button>

                {retirementConflict ? (
                  <button
                    type="button"
                    className="gestion-primary"
                    disabled={busy}
                    onClick={() => {
                      setRetirement(null)
                      changeTab('Programaci\u00f3n')
                    }}
                  >
                    Ver programaci&oacute;n
                  </button>
                ) : (
                  <button
                    type="button"
                    className="gestion-desactivar"
                    disabled={busy || impactLoading || !retirementImpact || retirementImpact.bloqueado}
                    onClick={() => void confirmRetirement()}
                  >
                    {busy ? 'Procesando...' : 'Confirmar desactivaci\u00f3n'}
                  </button>
                )}
              </div>
            </div>
          </Modal>
        )}

        {edit && def && (
          <Modal
            title={
              tab === 'Rutas'
                ? 'Editar ruta'
                : tab === 'Buses'
                  ? 'Editar bus'
                  : 'Editar conductor'
            }
            busy={busy}
            close={closeEdit}
          >
            <form
              className="stack"
              noValidate
                onChange={() => setEditErrors({})}
                onSubmit={(e) => saveCatalog(e, edit)}
            >
              {error && <Notice>{error}</Notice>}

              {catalogFields(edit)}

              {(tab === 'Rutas' || tab === 'Buses') && (
                <SubidaImagen
                  tipo={tab === 'Rutas' ? 'destino' : 'bus'}
                  id={Number(edit[def[1]])}
                  token={token}
                  imagenPublicId={
                    typeof edit.imagen_public_id === 'string'
                      ? edit.imagen_public_id
                      : null
                  }
                  imagenUrl={
                    typeof edit.imagen_url === 'string'
                      ? edit.imagen_url
                      : null
                  }
                  alt={
                    tab === 'Rutas'
                      ? `Imagen de destino ${String(edit.destino)}`
                      : `Imagen del bus ${String(edit.placa)}`
                  }
                  onSaved={(imagen) => {
                    setEdit((current) => current ? {
                      ...current,
                      imagen_public_id: imagen.imagen_public_id ?? '',
                      imagen_url: imagen.imagen_url ?? '',
                    } : current)
                    V((n) => n + 1)
                  }}
                />
              )}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={closeEdit}
                >
                  Cancelar
                </button>

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Save size={17} />

                  {busy
                    ? 'Guardando…'
                    : 'Guardar cambios'}
                </button>
              </div>
            </form>
          </Modal>
        )}

        {/* Ventana emergente de reasignación */}

        {edit && tab === 'Programación' && (
          <Modal
            title="Reasignar viaje"
            busy={busy}
            close={closeEdit}
          >
            <form
              className="stack"
              noValidate
                onChange={() => setEditErrors({})}
                onSubmit={(e) => saveTrip(e, edit)}
            >
              {error && <Notice>{error}</Notice>}

              {tripFields(edit)}

              <div className="gestion-modal-actions">
                <button
                  type="button"
                  className="gestion-secondary"
                  disabled={busy}
                  onClick={closeEdit}
                >
                  Cancelar
                </button>

                <button
                  type="submit"
                  className="gestion-primary"
                  disabled={busy}
                >
                  <Save size={17} />
                  Guardar cambios
                </button>
              </div>
            </form>
          </Modal>
        )}

      </div>
    </main>
  )
}