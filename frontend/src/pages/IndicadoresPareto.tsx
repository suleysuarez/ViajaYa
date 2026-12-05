import { downloadCsv } from '../utils/exportCsv'
import { useId } from 'react'
import { ChartColumn } from 'lucide-react'

type RouteSale = {
  origen: string
  destino: string
  vendidos: number
  acumulado?: number
}

export function IndicadoresPareto({
  data,
}: {
  data: RouteSale[]
}) {
  const gradientId = useId()

  const routes = [...data]
    .sort((a, b) => Number(b.vendidos) - Number(a.vendidos))
    .slice(0, 10)

  const max = Math.max(1, ...routes.map(r => Number(r.vendidos)))

  const width = Math.max(340, routes.length * 110 + 100)
  const step = (width - 100) / Math.max(1, routes.length)

  const hasAccumulated = routes.length > 0 && routes.every(
    r => typeof r.acumulado === 'number'
      && Number.isFinite(r.acumulado)
      && r.acumulado >= 0
      && r.acumulado <= 100
  )

  return (
    <section className="card gestion-chart a1-pareto">
      <div className="gestion-chart-heading">
        <div>
          <h2>Demanda por ruta</h2>
          <p>Distribuci&oacute;n y concentraci&oacute;n de ventas</p>
        </div>
        <ChartColumn size={23} aria-hidden="true" />
      </div>

      {!routes.length ? (
        <div className="a1-chart-empty">
          No hay ventas en este per&iacute;odo.
        </div>
      ) : (
        <>
          <div className="a1-pareto-scroll">
            <svg
              viewBox={`0 0 ${width} 235`}
              aria-hidden="true"
            >
              <defs>
                <linearGradient
                  id={gradientId}
                  x1="0%"
                  y1="0%"
                  x2="0%"
                  y2="100%"
                >
                  <stop offset="0%" stopColor="#528fb9" />
                  <stop offset="100%" stopColor="#a4c6dc" />
                </linearGradient>
              </defs>


              {[0, 25, 50, 75, 100].map(value => {
                const y = 175 - value * 1.35

                return (
                  <g key={value}>
                    <line
                      x1="45" x2={width - 45}
                      y1={y} y2={y}
                      stroke="#dce5ed"
                      strokeDasharray="4 5"
                    />
                    <text x="39" y={y + 4}
                      textAnchor="end"
                      fontSize="10" fill="#536779">
                      {Number((max * value / 100).toFixed(2))}
                    </text>

                    {hasAccumulated && (
                      <text x={width - 39} y={y + 4}
                        fontSize="10" fill="#397f86">
                        {value}%
                      </text>
                    )}
                  </g>
                )
              })}

              {hasAccumulated && (
                <line
                  x1="45" x2={width - 45}
                  y1="67" y2="67"
                  stroke="#d97736"
                  strokeDasharray="5 4"
                />
              )}

              {routes.map((route, i) => {
                const x = 50 + step * (i + 0.5)
                const height = Number(route.vendidos) / max * 135
                const barWidth = Math.min(42, step * 0.6)

                return (
                  <g key={i}>
                    <rect
                      x={x - barWidth / 2}
                      y={175 - height}
                      width={barWidth}
                      height={height}
                      rx="6"
                      fill={`url(#${gradientId})`}
                    />

                    <text
                      x={x}
                      y={165 - height}
                      textAnchor="middle"
                      fontSize="12"
                      fontWeight="600"
                      fill="#24445c"
                    >
                      {route.vendidos}
                    </text>

                    <text
                      x={x}
                      y="195"
                      textAnchor="middle"
                      fontSize="10"
                      fill="#536779"
                    >
                      {route.origen}
                    </text>

                    <text
                      x={x}
                      y="210"
                      textAnchor="middle"
                      fontSize="10"
                      fill="#536779"
                    >
                      {route.destino}
                    </text>
                  </g>
                )
              })}

              {hasAccumulated && (
                <>
                  <polyline
                    points={routes.map((r, i) =>
                      `${50 + step * (i + 0.5)},${175 - r.acumulado! * 1.35}`
                    ).join(' ')}
                    fill="none"
                    stroke="#397f86"
                    strokeWidth="2.5"
                    strokeLinejoin="round"
                  />

                  {routes.map((r, i) => (
                    <circle
                      key={i}
                      cx={50 + step * (i + 0.5)}
                      cy={175 - r.acumulado! * 1.35}
                      r="4"
                      fill="#397f86"
                      stroke="white"
                      strokeWidth="1.5"
                    />
                  ))}
                </>
              )}
            </svg>
          </div>

          <div className="a1-pareto-legend">
            <span>
              <i className="a1-pareto-dot" />
              Tiquetes vendidos
            </span>

            {hasAccumulated && (
              <span>
                <i className="a1-pareto-line" />
                Porcentaje acumulado
              </span>
            )}
          </div>

          <details className="a1-pareto-details">
            <summary>Ver detalle por ruta</summary>

            <div className="a1-table-actions">
              <button
                type="button"
                className="gestion-secondary"
                onClick={() => downloadCsv(
                  'ViajaYa-demanda-por-ruta',
                  hasAccumulated
                    ? ['Origen', 'Destino', 'Tiquetes', 'Acumulado (%)']
                    : ['Origen', 'Destino', 'Tiquetes'],
                  routes.map(r => hasAccumulated
                    ? [r.origen, r.destino, r.vendidos, r.acumulado]
                    : [r.origen, r.destino, r.vendidos]
                  ),
                )}
              >
                Descargar CSV
              </button>
            </div>

            <table>
              <thead>
                <tr>
                  <th scope="col">Ruta</th>
                  <th scope="col">Tiquetes</th>
                  {hasAccumulated && <th scope="col">Acumulado</th>}
                </tr>
              </thead>

              <tbody>
                {routes.map((r, i) => (
                  <tr key={i}>
                    <td>{r.origen} - {r.destino}</td>
                    <td>{r.vendidos}</td>
                    {hasAccumulated && (
                      <td>{r.acumulado!.toFixed(1)} %</td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        </>
      )}
    </section>
  )
}
