import { useState } from 'react'
import { downloadCsv } from '../utils/exportCsv'

type TripRow = Record<string, string | number>

export function IndicadoresViajes({ data }: { data: TripRow[] }) {
  const [page, setPage] = useState(0)
  const pageSize = 5

  const rows = [...data].sort(
    (a, b) => Number(b.ocupadas) - Number(a.ocupadas),
  )

  const pages = Math.max(1, Math.ceil(rows.length / pageSize))
  const current = Math.min(page, pages - 1)
  const visible = rows.slice(current * pageSize, (current + 1) * pageSize)

  return (
    <details className="a1-pareto-details">
      <summary>Ver detalle por viaje</summary>

      {!rows.length ? (
        <p className="a1-chart-empty">
          No hay viajes en este per&iacute;odo.
        </p>
      ) : (
        <>
          <div className="a1-table-actions">
            <button
              type="button"
              className="gestion-secondary"
              onClick={() => downloadCsv(
                'ViajaYa-ocupacion-por-viaje',
                ['Viaje', 'Asientos ocupados', 'Capacidad'],
                visible.map(r => [
                  r.id_viaje,
                  r.ocupadas,
                  r.capacidad,
                ]),
              )}
            >
              Descargar CSV
            </button>
          </div>

          <div className="a1-trip-table">
            <table>
              <thead>
                <tr>
                  <th scope="col">Viaje</th>
                  <th scope="col">Ocupados</th>
                  <th scope="col">Capacidad</th>
                </tr>
              </thead>

              <tbody>
                {visible.map((r, i) => (
                  <tr key={r.id_viaje ?? i}>
                    <td>{r.id_viaje != null ? '#' + r.id_viaje : '—'}</td>
                    <td>{r.ocupadas}</td>
                    <td>{r.capacidad}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="a1-trip-pagination">
            <button
              type="button"
              className="gestion-secondary"
              disabled={current === 0}
              onClick={() => setPage(current - 1)}
            >
              Anterior
            </button>

            <span>P&aacute;gina {current + 1} de {pages}</span>

            <button
              type="button"
              className="gestion-secondary"
              disabled={current >= pages - 1}
              onClick={() => setPage(current + 1)}
            >
              Siguiente
            </button>
          </div>
        </>
      )}
    </details>
  )
}
