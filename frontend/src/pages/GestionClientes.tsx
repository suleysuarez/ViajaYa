
import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  Users,
  Search,
  Eye,
  X,
  Star,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  ShoppingBag,
} from 'lucide-react'

import { apiRequest, type Token } from '../services/api'
import { Notice, Empty } from '../components/UI'
import { TableSkeleton } from '../components/AdminModuleLoading'
import { money } from '../utils/format'

import './gestion-clientes.css'

type Cliente = {
  id_usuario: number
  nombre: string
  apellido: string
  correo: string
  tipo_documento: string | null
  num_documento: string | null
  telefono: string | null
  fecha_registro: string
  puntos_acumulados: number
}

type Compra = {
  id_compra: number
  id_usuario: number
  fecha_compra: string
  total: number | string
  puntos_ganados: number
  estado: string
}

type ClientesPaginados = {
  clientes: Cliente[]
  total: number
  page: number
  size: number
  total_paginas: number
}

const PAGE_SIZE = 20

function nombreCompleto(cliente: Cliente) {
  return `${cliente.nombre} ${cliente.apellido}`.trim()
    || 'Sin nombre'
}

function documento(cliente: Cliente) {
  return cliente.num_documento
    ? `${cliente.tipo_documento || ''} ${cliente.num_documento}`.trim()
    : 'No registrado'
}

function fecha(value: string) {
  const date = value.slice(0, 10).split('-')

  return date.length === 3
    ? date.reverse().join('/')
    : value
}

function iniciales(cliente: Cliente) {
  return (
    `${cliente.nombre.charAt(0)}${cliente.apellido.charAt(0)}`
      .toUpperCase() || 'C'
  )
}

function errorMessage(error: unknown) {
  return error instanceof Error
    ? error.message
    : 'No se pudo completar la consulta.'
}

/* =========================================
   PAGINACIÓN
   ========================================= */

function Paginacion({
  page,
  hasNext,
  busy,
  change,
  total,
}: {
  page: number
  hasNext: boolean
  busy: boolean
  change: (page: number) => void
  total?: number
}) {
  return (
    <div className="clientes-pagination">
      <button
        type="button"
        className="gestion-secondary"
        disabled={busy || page <= 1}
        onClick={() => change(page - 1)}
      >
        <ChevronLeft size={17} />
        Anterior
      </button>

      <span>
        Página {page}
        {total !== undefined && ` de ${Math.max(1, total)}`}
      </span>

      <button
        type="button"
        className="gestion-secondary"
        disabled={busy || !hasNext}
        onClick={() => change(page + 1)}
      >
        Siguiente
        <ChevronRight size={17} />
      </button>
    </div>
  )
}

/* =========================================
   DETALLE DEL CLIENTE
   ========================================= */

function DetalleCliente({
  id,
  token,
  close,
}: {
  id: number
  token: Token
  close: () => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)

  const [cliente, setCliente] = useState<Cliente | null>(null)
  const [compras, setCompras] = useState<Compra[]>([])

  const [loading, setLoading] = useState(true)
  const [loadingCompras, setLoadingCompras] = useState(true)

  const [error, setError] = useState('')
  const [errorCompras, setErrorCompras] = useState('')
  const [page, setPage] = useState(1)

  useEffect(() => {
    const element = dialog.current

    if (element && !element.open) element.showModal()

    return () => {
      if (element?.open) element.close()
    }
  }, [])

  useEffect(() => {
    let active = true

    setLoading(true)
    setError('')

    apiRequest<Cliente>(
      `/acceso/admin/clientes/${id}`,
      token,
    )
      .then((data) => {
        if (active) setCliente(data)
      })
      .catch((e) => {
        if (active) setError(errorMessage(e))
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [id, token])

  useEffect(() => {
    let active = true

    setLoadingCompras(true)
    setErrorCompras('')
    setCompras([])

    apiRequest<Compra[]>(
      `/acceso/admin/clientes/${id}/compras?page=${page}&size=${PAGE_SIZE}`,
      token,
    )
      .then((data) => {
        if (active) setCompras(data)
      })
      .catch((e) => {
        if (active) setErrorCompras(errorMessage(e))
      })
      .finally(() => {
        if (active) setLoadingCompras(false)
      })

    return () => {
      active = false
    }
  }, [id, token, page])

  return (
    <dialog
      ref={dialog}
      className="gestion-modal clientes-modal"
      aria-labelledby="cliente-modal-title"
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
    >
      <div className="gestion-modal-header">
        <div>
          <span className="gestion-modal-label">
            ViajaYa · Clientes
          </span>

          <h2 id="cliente-modal-title">
            Información del cliente
          </h2>
        </div>

        <button
          type="button"
          className="gestion-close"
          aria-label="Cerrar detalle"
          onClick={close}
        >
          <X size={21} />
        </button>
      </div>

      {loading && <p role="status">Consultando cliente...</p>}

      {error && <Notice>{error}</Notice>}

      {!loading && !error && cliente && (
        <>
          <div className="clientes-profile">
            <div className="clientes-avatar large">
              {iniciales(cliente)}
            </div>

            <div>
              <h2>{nombreCompleto(cliente)}</h2>
              <p>{cliente.correo}</p>
              <small>Cliente #{cliente.id_usuario}</small>
            </div>
          </div>

          <div className="clientes-detail-grid">
            <div>
              <small>Documento</small>
              <strong>{documento(cliente)}</strong>
            </div>

            <div>
              <small>Teléfono</small>
              <strong>
                {cliente.telefono || 'No registrado'}
              </strong>
            </div>

            <div>
              <small>Fecha de registro</small>
              <strong>{fecha(cliente.fecha_registro)}</strong>
            </div>

            <div>
              <small>Correo electrónico</small>
              <strong>{cliente.correo}</strong>
            </div>
          </div>

          <div className="clientes-points-panel">
            <Star size={28} />

            <div>
              <small>Puntos acumulados</small>
              <strong>
                {cliente.puntos_acumulados.toLocaleString('es-CO')}
              </strong>
            </div>
          </div>

          <div className="clientes-history-title">
            <ShoppingBag size={21} />
            <h3>Historial de compras</h3>
          </div>

          {loadingCompras && (
            <p role="status">Consultando compras...</p>
          )}

          {errorCompras && <Notice>{errorCompras}</Notice>}

          {!loadingCompras && !errorCompras && (
            <>
              {compras.length === 0 ? (
                <Empty title="Sin compras en esta página">
                  No hay compras para mostrar.
                </Empty>
              ) : (
                <div className="clientes-table-scroll">
                  <table className="clientes-table">
                    <thead>
                      <tr>
                        <th scope="col">Compra</th>
                        <th scope="col">Fecha</th>
                        <th scope="col">Total</th>
                        <th scope="col">Puntos</th>
                        <th scope="col">Estado</th>
                      </tr>
                    </thead>

                    <tbody>
                      {compras.map((compra) => (
                        <tr key={compra.id_compra}>
                          <td>#{compra.id_compra}</td>
                          <td>{fecha(compra.fecha_compra)}</td>
                          <td>{money(Number(compra.total))}</td>
                          <td>{compra.puntos_ganados}</td>
                          <td>
                            <span
                              className="clientes-order-status"
                              data-status={compra.estado}
                            >
                              {compra.estado.replace(/_/g, ' ')}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {(page > 1 || compras.length === PAGE_SIZE) && (
                <Paginacion
                  page={page}
                  hasNext={compras.length === PAGE_SIZE}
                  busy={loadingCompras}
                  change={setPage}
                />
              )}
            </>
          )}
        </>
      )}

      <div className="gestion-modal-actions">
        <button
          type="button"
          className="gestion-secondary"
          onClick={close}
        >
          Cerrar
        </button>
      </div>
    </dialog>
  )
}

/* =========================================
   MÓDULO ADMINISTRATIVO DE CLIENTES
   ========================================= */

export function GestionClientes({ token, onLoadingChange }: { token: Token; onLoadingChange?: (loading: boolean) => void }) {
  const [input, setInput] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [revision, setRevision] = useState(0)

  const [data, setData] = useState<ClientesPaginados | null>(null)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState<number | null>(null)

  useEffect(() => {
    let active = true

    setBusy(true)
    onLoadingChange?.(true)
    setError('')

    const params = new URLSearchParams({
      page: String(page),
      size: String(PAGE_SIZE),
    })

    if (search) params.set('buscar', search)

    apiRequest<ClientesPaginados>(
      `/acceso/admin/clientes?${params}`,
      token,
    )
      .then((result) => {
        if (active) setData(result)
      })
      .catch((e) => {
        if (active) setError(errorMessage(e))
      })
      .finally(() => {
        if (active) {
          setBusy(false)
          onLoadingChange?.(false)
        }
      })

    return () => {
      active = false
    }
  }, [token, search, page, revision, onLoadingChange])
useEffect(() => {
  const texto = input.trim()

  if (texto === search) return

  const timer = window.setTimeout(() => {
    setPage(1)
    setSearch(texto)
  }, 300)

  return () => window.clearTimeout(timer)
}, [input, search])

  function buscar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setPage(1)
    setSearch(input.trim())
    setRevision((old) => old + 1)
  }

  function limpiar() {
    setInput('')
    setSearch('')
    setPage(1)
    setRevision((old) => old + 1)
  }

  return (
    <section className="clientes-module">

      <div className="card clientes-overview">
        <div className="clientes-overview-icon">
          <Users size={28} />
        </div>

        <div>
          <small>
            {search ? 'Clientes encontrados' : 'Clientes registrados'}
          </small>

          <strong>
            {busy || !data
              ? '—'
              : data.total.toLocaleString('es-CO')}
          </strong>
        </div>

        <button
          type="button"
          className="gestion-secondary clientes-refresh"
          disabled={busy}
          aria-busy={busy}
          onClick={() => setRevision((old) => old + 1)}
        >
          <RefreshCw size={17} className={busy ? 'gestion-spinning' : ''} aria-hidden="true" />
          Actualizar
        </button>
      </div>

      <div className="card clientes-list">

        <div className="clientes-list-heading">
          <h3>Directorio de clientes</h3>

          <p>
            Consulta la información, compras y puntos
            de los usuarios registrados.
          </p>
        </div>

        <form
          className="clientes-search-form"
          onSubmit={buscar}
        >
          <label className="clientes-search">
            <Search size={19} />

            <input
              type="search"
              aria-label="Buscar clientes"
              placeholder="Buscar por nombre, correo o documento..."
              maxLength={100}
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
          </label>

          <button
            type="submit"
            className="gestion-primary"
            disabled={busy}
          >
            <Search size={17} />
            Buscar
          </button>

          <button
            type="button"
            className="gestion-secondary"
            onClick={limpiar}
            disabled={busy}
          >
            <X size={17} />
            Limpiar
          </button>
        </form>



        {error && <Notice>{error}</Notice>}

        {busy && !data ? <div className="clientes-skeleton-wrap"><div className="module-kpi-skeleton-grid">{Array.from({ length: 3 }, (_, i) => <div className="module-kpi-skeleton-card card" key={i}><span className="module-shimmer-line is-label" /><span className="module-shimmer-line is-value" /></div>)}</div><TableSkeleton columns={6} /></div> : !error && data && (
          <>
            {data.clientes.length === 0 ? (
              <Empty title="No se encontraron clientes">
                {search
                  ? 'Intenta con otro criterio de búsqueda.'
                  : 'No hay clientes registrados en esta página.'}
              </Empty>
            ) : (
              <div className="clientes-table-scroll">
                <table className="clientes-table">
                  <thead>
                    <tr>
                      <th scope="col">Cliente</th>
                      <th scope="col">Documento</th>
                      <th scope="col">Teléfono</th>
                      <th scope="col">Registro</th>
                      <th scope="col">Puntos</th>
                      <th scope="col">Acciones</th>
                    </tr>
                  </thead>

                  <tbody>
                    {data.clientes.map((cliente) => (
                      <tr key={cliente.id_usuario}>
                        <td>
                          <div className="clientes-person">
                            <div className="clientes-avatar">
                              {iniciales(cliente)}
                            </div>

                            <div>
                              <strong>
                                {nombreCompleto(cliente)}
                              </strong>
                              <small>{cliente.correo}</small>
                            </div>
                          </div>
                        </td>

                        <td>{documento(cliente)}</td>

                        <td>
                          {cliente.telefono || 'No registrado'}
                        </td>

                        <td>
                          {fecha(cliente.fecha_registro)}
                        </td>

                        <td>
                          <span className="clientes-points">
                            <Star size={15} />
                            {cliente.puntos_acumulados}
                          </span>
                        </td>

                        <td>
                          <button
                            type="button"
                            className="clientes-view-button"
                            onClick={() => setSelected(cliente.id_usuario)}
                            aria-label={`Ver detalle de ${nombreCompleto(cliente)}`}
                          >
                            <Eye size={17} />
                            Ver detalle
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <p className="clientes-loading">
              {data.total > 0
                ? `Mostrando ${(page - 1) * PAGE_SIZE + 1}-${Math.min(page * PAGE_SIZE, data.total)} de ${data.total} registros`
                : '0 registros'}
            </p>

            <Paginacion
              page={page}
              total={data.total_paginas}
              hasNext={page < data.total_paginas}
              busy={busy}
              change={setPage}
            />
          </>
        )}
      </div>

      {selected !== null && (
        <DetalleCliente
          key={selected}
          id={selected}
          token={token}
          close={() => setSelected(null)}
        />
      )}
    </section>
  )
}
