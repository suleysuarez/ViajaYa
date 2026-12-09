import { useState } from 'react'
import { downloadCsv } from '../utils/exportCsv'

type RouteSale = {
  origen: string
  destino: string
  vendidos: number
  acumulado?: number
  ingresos?: number
}

export function IndicadoresPareto({ data }: { data: RouteSale[] }) {
  const [metric, setMetric] = useState<'ingresos' | 'tiquetes'>('ingresos')
  const hasRevenue = data.some(route => Number(route.ingresos ?? 0) > 0)
  const effectiveMetric = metric === 'ingresos' && hasRevenue ? 'ingresos' : 'tiquetes'
  const valueOf = (route: RouteSale) =>
    effectiveMetric === 'ingresos' ? Number(route.ingresos ?? 0) : Number(route.vendidos)
  const routes = [...data].sort((a, b) => valueOf(b) - valueOf(a)).slice(0, 10)
  const totalValue = routes.reduce((sum, route) => sum + valueOf(route), 0)
  const max = Math.max(1, ...routes.map(valueOf))
  const cumulativeIsValid = routes.length > 0 && routes.every((route, index) => (
    typeof route.acumulado === 'number' &&
    Number.isFinite(route.acumulado) &&
    route.acumulado >= 0 &&
    route.acumulado <= 100 &&
    (index === 0 || route.acumulado >= (routes[index - 1].acumulado ?? 0))
  ))
  const cumulativePoints = cumulativeIsValid
    ? routes.map((route, index) => {
        const x = routes.length === 1 ? 50 : 5 + index * 90 / (routes.length - 1)
        return `${x},${100 - (route.acumulado ?? 0)}`
      }).join(' ')
    : ''

  const formatValue = (value: number) => metric === 'ingresos'
    ? '$' + value.toLocaleString('es-CO', { maximumFractionDigits: 0 })
    : value.toLocaleString('es-CO') + ' tiquetes'

  return (
    <section className="card gestion-chart a1-pareto">
      <div className="gestion-chart-heading">
        <div>
          <h2>Demanda por ruta</h2>
          <p>Distribución y concentración de ventas</p>
        </div>
        <div className="dashboard-route-switch" role="group" aria-label="Métrica de demanda">
          <button type="button" aria-pressed={metric === 'ingresos'} onClick={() => setMetric('ingresos')}>Por ingresos</button>
          <button type="button" aria-pressed={metric === 'tiquetes'} onClick={() => setMetric('tiquetes')}>Por tiquetes</button>
        </div>
      </div>

      {!routes.length ? (
        <div className="a1-chart-empty">No hay ventas en este período.</div>
      ) : (
        <>
          <div className="dashboard-route-list">
            {routes.map((route, index) => {
              const value = valueOf(route)
              const percentage = totalValue > 0 ? value / totalValue * 100 : 0
              return (
                <div className="dashboard-route-row" key={`${route.origen}-${route.destino}`}>
                  <div className="dashboard-route-copy">
                    <strong>{route.origen} — {route.destino}</strong>
                    <span>{formatValue(value)} ({percentage.toFixed(0)} %)</span>
                  </div>
                  <div className="dashboard-route-track">
                    <svg viewBox="0 0 100 8" preserveAspectRatio="none" aria-hidden="true">
                      <rect
                        x="0"
                        y="0"
                        width={Math.max(0, value / max * 100)}
                        height="8"
                        rx="4"
                        className={index === 3 ? 'is-accent' : ''}
                      />
                    </svg>
                  </div>
                </div>
              )
            })}
          </div>

          {cumulativeIsValid && (
            <svg className="dashboard-cumulative-line" viewBox="0 0 100 100" role="img" aria-label="Porcentaje acumulado de ventas por ruta">
              <polyline points={cumulativePoints} fill="none" stroke="#e83c5c" strokeWidth="2" vectorEffect="non-scaling-stroke" />
            </svg>
          )}

          <div className="dashboard-pareto-footer">
            <details className="a1-pareto-details dashboard-trip-details">
              <summary>Ver detalle por ruta <span aria-hidden="true">→</span></summary>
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
                    <td>{typeof route.acumulado === 'number' && Number.isFinite(route.acumulado) && route.acumulado >= 0 && route.acumulado <= 100 ? route.acumulado.toFixed(1) + ' %' : '—'}</td>
                  </tr>
                ))}</tbody>
              </table>
            </details>
            <small>{routes.length} {routes.length === 1 ? 'ruta con ventas' : 'rutas con ventas'}</small>
          </div>
        </>
      )}
    </section>
  )
}
