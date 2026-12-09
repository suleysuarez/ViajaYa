import { downloadCsv } from '../utils/exportCsv'

type RouteSale = {
  origen: string
  destino: string
  vendidos: number
  acumulado?: number
}

export function IndicadoresPareto({ data }: { data: RouteSale[] }) {
  const routes = [...data]
    .sort((a, b) => Number(b.vendidos) - Number(a.vendidos))
    .slice(0, 6)
  const max = Math.max(1, ...routes.map(route => Number(route.vendidos)))

  return (
    <section className="card gestion-chart a1-pareto">
      <div className="gestion-chart-heading">
        <div>
          <h2>Demanda por ruta</h2>
          <p>Distribución y concentración de ventas</p>
        </div>
      </div>

      {!routes.length ? (
        <div className="a1-chart-empty">No hay ventas en este período.</div>
      ) : (
        <>
          <div className="dashboard-route-list">
            {routes.map((route, index) => (
              <div className="dashboard-route-row" key={`${route.origen}-${route.destino}`}>
                <div className="dashboard-route-copy">
                  <strong>{route.origen} — {route.destino}</strong>
                  <span>{Number(route.vendidos).toLocaleString('es-CO')} tiquetes{typeof route.acumulado === 'number' ? ` · ${route.acumulado.toFixed(0)} % acum.` : ''}</span>
                </div>
                <div className="dashboard-route-track">
                  <div
                    className={index === 3 ? 'is-accent' : ''}
                    style={{ width: `${Math.max(3, Number(route.vendidos) / max * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
          <details className="a1-pareto-details">
            <summary>Ver detalle por ruta</summary>
            <div className="a1-table-actions">
              <button
                type="button"
                className="gestion-secondary"
                onClick={() => downloadCsv(
                  'ViajaYa-demanda-por-ruta',
                  ['Origen', 'Destino', 'Tiquetes', 'Acumulado (%)'],
                  routes.map(route => [route.origen, route.destino, route.vendidos, route.acumulado ?? '']),
                )}
              >
                Descargar CSV
              </button>
            </div>
            <table>
              <thead><tr><th scope="col">Ruta</th><th scope="col">Tiquetes</th><th scope="col">Acumulado</th></tr></thead>
              <tbody>{routes.map((route, index) => (
                <tr key={index}>
                  <td>{route.origen} — {route.destino}</td>
                  <td>{route.vendidos}</td>
                  <td>{typeof route.acumulado === 'number' ? route.acumulado.toFixed(1) + ' %' : '—'}</td>
                </tr>
              ))}</tbody>
            </table>
          </details>
        </>
      )}
    </section>
  )
}
