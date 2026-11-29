import {
  useState,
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
} from 'lucide-react'

import { apiRequest, type Token } from '../services/api'
import { Title, Notice, Empty } from '../components/UI'
import { day, money } from '../utils/format'

type Row = Record<string, string | number>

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

const tabs = [
  { name: 'Indicadores', icon: LayoutDashboard },
  { name: 'Rutas', icon: Route },
  { name: 'Buses', icon: Bus },
  { name: 'Conductores', icon: Users },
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

type KPI = {
  demanda: {
    origen: string
    destino: string
    vendidos: number
  }[]
  ocupacion_por_viaje: Row[]
  [s: string]: unknown
}

function Modal({
  title,
  busy,
  close,
  children,
}: {
  title: string
  busy: boolean
  close: () => void
  children: ReactNode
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
      className="gestion-modal"
      aria-labelledby="gestion-modal-title"
      onCancel={(e) => {
        e.preventDefault()
        if (!busy) close()
      }}
    >
      <div className="gestion-modal-header">
        <div>
          <span className="gestion-modal-label">
            ViajaYa · Administración
          </span>

          <h2 id="gestion-modal-title">{title}</h2>
        </div>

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

export function Gestion({ token }: { token: Token }) {
  const [tab, T] = useState('Indicadores')
  const [rows, R] = useState<Row[]>([])
  const [metrics, K] = useState<KPI | null>(null)
  const [error, E] = useState('')
  const [success, setSuccess] = useState('')
  const [busy, B] = useState(false)
  const [rev, V] = useState(0)
  const [edit, X] = useState<Row | null>(null)
  const [page, P] = useState(1)

  const [bus, S] = useState<number | null>(null)
  const [seats, H] = useState<Row[]>([])
  const [from, F] = useState(day())
  const [until, U] = useState(day())

  const [catalogs, C] = useState<Record<string, Row[]>>({})

  const lock = useRef(false)

  const def = catalogos[tab as keyof typeof catalogos]

  const sched =
    tab === 'Programación' || tab === 'Despachos'

  useEffect(() => {
    let active = true

    B(true)
    E('')

    async function load() {
      if (tab === 'Indicadores') {
        const k = await apiRequest<KPI>(
          '/venta/admin/kpis?desde=' +
            from +
            '&hasta=' +
            until,
          token,
        )

        if (active) K(k)
      } else {
        const path = def
          ? '/programacion/admin/' + def[0]
          : sched
            ? '/programacion/admin/viajes'
            : '/venta/admin/' +
              tab.toLowerCase() +
              '?size=30&page=' +
              page

        const [items, options, s] = await Promise.all([
          apiRequest<Row[]>(path, token),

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
        ])

        if (active) {
          R(items)
          C(options)
          H(s)
        }
      }
    }

    load()
      .catch((e) => {
        if (active) E(e.message)
      })
      .finally(() => {
        if (active) B(false)
      })

    return () => {
      active = false
    }
  }, [tab, def, sched, token, from, until, rev, page, bus])

  async function save(
    path: string,
    method: string,
    data?: unknown,
    message = 'Cambios guardados correctamente.',
  ) {
    if (lock.current) return

    lock.current = true
    B(true)
    E('')
    setSuccess('')

    try {
      await apiRequest(path, token, method, data)

      X(null)
      setSuccess(message)
      V((n) => n + 1)
    } catch (e) {
      E((e as Error).message)
    } finally {
      lock.current = false
      B(false)
    }
  }

  function changeTab(name: string) {
    if (lock.current) return

    T(name)
    P(1)
    X(null)
    S(null)
    R([])
    E('')
    setSuccess('')
  }

  function openEdit(row: Row) {
    E('')
    setSuccess('')
    X(row)
  }

  function closeEdit() {
    if (lock.current) return
    X(null)
    E('')
  }

  function toggleStatus(row: Row) {
    if (!def || busy) return

    const path =
      '/programacion/' + def[0] + '/' + row[def[1]]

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

  function saveCatalog(
    e: FormEvent<HTMLFormElement>,
    record?: Row,
  ) {
    e.preventDefault()

    if (!def) return

    const data = Object.fromEntries(
      new FormData(e.currentTarget),
    )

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

    return (
      <div className="gestion-form-grid">
        {def.slice(2).map((k) => (
          <label key={k}>
            {etiqueta(k)}

            <input
              required
              name={k}
              defaultValue={record?.[k]}
              type={
                camposNumericos.includes(k)
                  ? 'number'
                  : 'text'
              }
              min={
                camposNumericos.includes(k)
                  ? k === 'precio_base'
                    ? 0
                    : 1
                  : undefined
              }
              step={k === 'precio_base' ? '0.01' : undefined}
            />
          </label>
        ))}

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
              ).map((v) => (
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

  function saveTrip(
    e: FormEvent<HTMLFormElement>,
    record?: Row,
  ) {
    e.preventDefault()

    const data = Object.fromEntries(
      new FormData(e.currentTarget),
    )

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
                >
                  {(catalogs[k] || []).map((r) => (
                    <option key={r[id]} value={r[id]}>
                      {r.placa ||
                        r.nombre ||
                        r.origen + ' → ' + r.destino}
                    </option>
                  ))}
                </select>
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
                  min={k === 'precio' ? '0.01' : undefined}
                  step={k === 'precio' ? '0.01' : undefined}
                />
              </label>
            ))}
          </div>
        )}
      </>
    )
  }

  function renderCell(key: string, value: string | number) {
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

      return (
        <span
          className={
            'gestion-status ' +
            (inactive
              ? 'gestion-status-inactive'
              : 'gestion-status-active')
          }
        >
          {String(value).replace(/_/g, ' ')}
        </span>
      )
    }

    if (camposMoneda.includes(key) && value != null) {
      return money(Number(value))
    }

    return String(value ?? '')
  }

  return (
    <main className="wrap section">
      <Title
        title="Centro de operaciones"
        label="Administración"
      />

      {/* Navegación administrativa */}

      <div className="tabs gestion-navigation">
        {tabs.map(({ name, icon: Icon }) => (
          <button
            key={name}
            aria-pressed={name === tab}
            onClick={() => changeTab(name)}
          >
            <Icon size={18} />
            <span>{name}</span>
          </button>
        ))}
      </div>

      {/* Mensajes del sistema */}

      {error && !edit && <Notice>{error}</Notice>}

      {success && (
        <div className="gestion-success" role="status">
          <CheckCircle size={19} />
          {success}
        </div>
      )}

      {busy && <p role="status">Actualizando…</p>}

      {tab === 'Indicadores' ? (
        <>
          <div className="fields">
            <label>
              Desde
              <input
                type="date"
                value={from}
                max={until}
                onChange={(e) => F(e.target.value)}
              />
            </label>

            <label>
              Hasta
              <input
                type="date"
                min={from}
                value={until}
                onChange={(e) => U(e.target.value)}
              />
            </label>
          </div>

          {metrics && (
            <>
              <div className="metrics">
                {Object.entries(metrics)
                  .filter(([, v]) => !Array.isArray(v))
                  .map(([k, v]) => (
                    <div key={k} className="card">
                      <small>{etiqueta(k)}</small>

                      <strong>
                        {[
                          'ingresos',
                          'reembolsos',
                          'ingreso_promedio_por_viaje',
                        ].includes(k)
                          ? money(Number(v))
                          : Number(v).toLocaleString(
                              'es-CO',
                              {
                                maximumFractionDigits: 1,
                              },
                            ) +
                            (k.includes('porcentaje')
                              ? ' %'
                              : '')}
                      </strong>
                    </div>
                  ))}
              </div>

              <section className="card">
                <h2>Demanda por ruta</h2>

                {metrics.demanda.length === 0 && (
                  <p>Todavía no hay ventas en este período.</p>
                )}

                {metrics.demanda.map((r) => (
                  <p key={r.origen + r.destino}>
                    {r.origen} → {r.destino}{' '}
                    <meter
                      min={0}
                      max={Math.max(
                        1,
                        ...metrics.demanda.map(
                          (x) => x.vendidos,
                        ),
                      )}
                      value={r.vendidos}
                    />{' '}
                    {r.vendidos}
                  </p>
                ))}
              </section>
            </>
          )}
        </>
      ) : (
        <>
          {/* Formulario para crear registros */}

          {def && (
            <form
              key={tab + rev}
              className="card stack gestion-card"
              onSubmit={(e) => saveCatalog(e)}
            >
              <h2>Agregar registro</h2>

              {catalogFields()}

              <button
                type="submit"
                className="gestion-primary"
                disabled={busy}
              >
                <Plus size={18} />
                Crear registro
              </button>
            </form>
          )}

          {/* Configuración de sillas */}

          {bus !== null && tab === 'Buses' && (
            <div className="card stack gestion-card">
              <h3>Sillas del bus {bus}</h3>

              <button
                type="button"
                className="gestion-secondary"
                onClick={() => S(null)}
              >
                Cerrar configuración
              </button>

              {seats.map((s) => (
                <form
                  className="fields"
                  key={s.id_silla}
                  onSubmit={(e) => {
                    e.preventDefault()

                    void save(
                      '/programacion/buses/' +
                        bus +
                        '/sillas/' +
                        s.id_silla,
                      'PUT',
                      Object.fromEntries(
                        new FormData(e.currentTarget),
                      ),
                    )
                  }}
                >
                  <span>Silla {s.numero_silla}</span>

                  <label>
                    Categoría

                    <select
                      name="categoria"
                      defaultValue={s.categoria}
                    >
                      <option value="ESTANDAR">
                        Normal
                      </option>
                      <option value="PREFERENCIAL">
                        Premium
                      </option>
                    </select>
                  </label>

                  <label>
                    Recargo

                    <input
                      name="recargo"
                      required
                      min="0"
                      step="0.01"
                      type="number"
                      defaultValue={s.recargo}
                    />
                  </label>

                  <button disabled={busy}>
                    Guardar silla
                  </button>
                </form>
              ))}
            </div>
          )}

          {/* Programación de viajes */}

          {tab === 'Programación' && (
            <form
              key={'viaje-' + rev}
              className="card stack gestion-card"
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

          {/* Tabla de registros */}

          {rows.length > 0 ? (
            <div className="table-scroll gestion-table">
              <table>
                <caption>
                  {tab} · {rows.length} registros
                </caption>

                <thead>
                  <tr>
                    {Object.keys(rows[0]).map((k) => (
                      <th key={k}>{etiqueta(k)}</th>
                    ))}

                    {(def || sched) && <th>Acciones</th>}
                  </tr>
                </thead>

                <tbody>
                  {rows.map((r, i) => (
                    <tr key={def ? r[def[1]] : r.id_viaje ?? i}>
                      {Object.keys(rows[0]).map((k) => (
                        <td key={k}>
                          {renderCell(k, r[k])}
                        </td>
                      ))}

                      {def && (
                        <td>
                          <div className="gestion-actions">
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
                                tab === 'Rutas' &&
                                r.estado === 'INACTIVA'
                                  ? 'gestion-activar'
                                  : 'gestion-desactivar'
                              }
                              onClick={() => toggleStatus(r)}
                            >
                              <Power size={15} />

                              {tab === 'Rutas' &&
                              r.estado === 'INACTIVA'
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
          ) : (
            !busy && (
              <Empty title="Sin registros">
                Los movimientos aparecerán aquí.
              </Empty>
            )
          )}

          {!def && !sched && (
            <div className="inline">
              <button
                disabled={page === 1 || busy}
                onClick={() => P((n) => n - 1)}
              >
                Anterior
              </button>

              <span>Página {page}</span>

              <button
                disabled={rows.length < 30 || busy}
                onClick={() => P((n) => n + 1)}
              >
                Siguiente
              </button>
            </div>
          )}
        </>
      )}

      {/* Ventana emergente de edición */}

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
            onSubmit={(e) => saveCatalog(e, edit)}
          >
            {error && <Notice>{error}</Notice>}

            {catalogFields(edit)}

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
                {busy ? 'Guardando…' : 'Guardar cambios'}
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
    </main>
  )
}
