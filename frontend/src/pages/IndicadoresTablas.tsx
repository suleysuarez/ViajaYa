import { useState } from 'react'
import { Download } from 'lucide-react'
import type { AdminIndicators } from '../utils/adminIndicators'
import { money } from '../utils/format'

type Column = {
  key: string
  label: string
  format?: 'money' | 'percent'
}

const PAGE_SIZE = 10

function formatCell(value: unknown, column: Column): string {
  if (value == null) return 'No disponible'

  if (column.format === 'money') {
    return money(Number(value))
  }

  if (column.format === 'percent') {
    return Number(value).toLocaleString('es-CO', {
      maximumFractionDigits: 2,
    }) + ' %'
  }

  return String(value)
}

function escapeCsv(value: unknown): string {
  let text = String(value ?? '')

  if (/^[=+@-]/.test(text) && !Number.isFinite(Number(text))) {
    text = "'" + text
  }

  return '"' + text.replace(/"/g, '""') + '"'
}

function downloadCsv(
  title: string,
  rows: object[],
  columns: Column[],
) {
  const lines = [
    columns.map(c => escapeCsv(c.label)).join(';'),
    ...rows.map(row =>
      columns.map(c =>
        escapeCsv((row as Record<string, unknown>)[c.key])
      ).join(';')
    ),
  ]

  const blob = new Blob(
    ['\\uFEFF' + lines.join('\\r\\n')],
    { type: 'text/csv;charset=utf-8;' },
  )

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = 'ViajaYa-' + title.replace(/[^a-zA-Z0-9]+/g, '-') + '.csv'

  document.body.appendChild(link)
  link.click()
  link.remove()

  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function DataTable({
  title,
  rows,
  columns,
}: {
  title: string
  rows?: object[]
  columns: Column[]
}) {
  const [page, setPage] = useState(1)

  const data = rows ?? []
  const totalPages = Math.max(1, Math.ceil(data.length / PAGE_SIZE))
  const current = Math.min(page, totalPages)
  const visible = data.slice(
    (current - 1) * PAGE_SIZE,
    current * PAGE_SIZE,
  )

  return (
    <article className="card a1-data-card">
      <header className="a1-data-header">
        <div>
          <h3>{title}</h3>
          <small>{data.length} registros</small>
        </div>

        <button
          type="button"
          className="gestion-secondary"
          disabled={!data.length}
          aria-label={'Exportar ' + title + ' en CSV'}
          onClick={() => downloadCsv(title, data, columns)}
        >
          <Download size={16} />
          CSV
        </button>
      </header>

      {data.length ? (
        <>
          <div className="table-scroll">
            <table>
              <caption>{title}</caption>
              <thead>
                <tr>
                  {columns.map(column => (
                    <th key={column.key} scope="col">
                      {column.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {visible.map((row, index) => (
                  <tr key={index}>
                    {columns.map(column => (
                      <td key={column.key}>
                        {formatCell(
                          (row as Record<string, unknown>)[column.key],
                          column,
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {totalPages > 1 && (
            <nav className="clientes-pagination" aria-label={'Paginar ' + title}>
              <button
                type="button"
                className="gestion-secondary"
                disabled={current <= 1}
                onClick={() => setPage(current - 1)}
              >
                Anterior
              </button>

              <span aria-live="polite">
                Pagina {current} de {totalPages}
              </span>

              <button
                type="button"
                className="gestion-secondary"
                disabled={current >= totalPages}
                onClick={() => setPage(current + 1)}
              >
                Siguiente
              </button>
            </nav>
          )}
        </>
      ) : (
        <p className="a1-data-empty">
          {rows == null
            ? 'Datos no disponibles.'
            : 'No hay registros para los filtros seleccionados.'}
        </p>
      )}
    </article>
  )
}

export function IndicadoresTablas({
  metrics,
}: {
  metrics: AdminIndicators
}) {
  return (
    <section className="a1-data-section" aria-label="Detalle de indicadores">
      <header className="a1-statistics-title">
        <h2>Detalle de indicadores</h2>
        <p>Distribuciones y registros del periodo seleccionado.</p>
      </header>

      <div className="a1-data-grid">

        <DataTable
          title="Ocupacion por ruta"
          rows={metrics.operacion?.ocupacion_por_ruta}
          columns={[
            { key: 'origen', label: 'Origen' },
            { key: 'destino', label: 'Destino' },
            { key: 'viajes', label: 'Viajes' },
            { key: 'ocupacion_promedio', label: 'Ocupacion', format: 'percent' },
          ]}
        />

        <DataTable
          title="Pasajeros por compra"
          rows={metrics.estadisticas_ventas?.pasajeros_por_compra}
          columns={[
            { key: 'pasajeros', label: 'Pasajeros' },
            { key: 'compras', label: 'Compras' },
          ]}
        />

        <DataTable
          title="Ventas por categoria"
          rows={metrics.estadisticas_ventas?.categorias}
          columns={[
            { key: 'categoria', label: 'Categoria' },
            { key: 'cantidad', label: 'Cantidad' },
            { key: 'recargo_promedio', label: 'Recargo promedio', format: 'money' },
          ]}
        />

        <DataTable
          title="Compras pendientes y expiradas"
          rows={metrics.estadisticas_ventas?.compras_pendientes}
          columns={[
            { key: 'estado', label: 'Estado' },
            { key: 'cantidad', label: 'Cantidad' },
            { key: 'valor', label: 'Valor', format: 'money' },
            { key: 'antiguedad_horas', label: 'Antiguedad (h)' },
          ]}
        />

        <DataTable
          title="Cancelaciones por ruta"
          rows={metrics.estadisticas_cancelaciones?.por_ruta}
          columns={[
            { key: 'origen', label: 'Origen' },
            { key: 'destino', label: 'Destino' },
            { key: 'cantidad', label: 'Cancelaciones' },
            { key: 'monto', label: 'Reembolsos', format: 'money' },
          ]}
        />

        <DataTable
          title="Distribucion de compras por cliente"
          rows={metrics.estadisticas_clientes?.distribucion_compras}
          columns={[
            { key: 'compras', label: 'Compras' },
            { key: 'clientes', label: 'Clientes' },
          ]}
        />

      </div>

      <DataTable
        title="Cancelaciones recientes"
        rows={metrics.estadisticas_cancelaciones?.recientes}
        columns={[
          { key: 'id_cancelacion', label: 'ID' },
          { key: 'fecha_cancelacion', label: 'Fecha' },
          { key: 'origen', label: 'Origen' },
          { key: 'destino', label: 'Destino' },
          { key: 'horas_anticipacion', label: 'Anticipacion (h)' },
          { key: 'porcentaje_reembolso', label: 'Reembolso', format: 'percent' },
          { key: 'monto_reembolso', label: 'Monto', format: 'money' },
        ]}
      />

      <p className="gestion-dashboard-note">
        Las exportaciones incluyen todos los registros recibidos
        para cada tabla, no solamente la pagina visible.
      </p>
    </section>
  )
}
