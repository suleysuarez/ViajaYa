import { money } from '../utils/format'

type TrendPoint = {
  periodo: string
  ingresos: number
  ventas?: number
  reembolsos?: number
}

type HeatPoint = {
  dia: number
  hora: number
  vendidos: number
}

type RefundPoint = {
  tramo: string
  cantidad: number
}

type PaymentStage = {
  etapa: string
  cantidad: number
}

export type AdvancedMetrics = {
  tendencia: TrendPoint[]
  demandaHoraria: HeatPoint[]
  reembolsos: RefundPoint[]
  pagos: PaymentStage[]
}

function EmptyChart({ pending }: { pending: boolean }) {
  return (
    <div className="a1-chart-empty">
      {pending
        ? 'Pendiente de integraci\u00f3n de datos.'
        : 'No hay datos para el per\u00edodo seleccionado.'}
    </div>
  )
}


function SalesTrend({ data }: { data?: TrendPoint[] }) {
  const values = data ?? []

  const series = [
    { key: 'ventas', label: 'Ventas brutas', color: '#397db4' },
    { key: 'reembolsos', label: 'Reembolsos', color: '#c45b5b' },
    { key: 'ingresos', label: 'Ingresos netos', color: '#27866a' },
  ] as const

  const numbers = values.flatMap(v =>
    series.map(item => v[item.key] ?? 0)
  )

  const min = Math.min(0, ...numbers)
  const max = Math.max(0, ...numbers)
  const range = max - min || 1

  const x = (i: number) =>
    90 + i * 480 / Math.max(1, values.length - 1)

  const y = (value: number) =>
    170 - (value - min) * 140 / range

  return (
    <section className="card a1-chart">
      <h3>Evoluci&oacute;n de ventas</h3>
      <p>Ventas brutas, reembolsos e ingresos netos.</p>

      {!values.length ? (
        <EmptyChart pending={!data} />
      ) : (
        <>
          <svg viewBox="0 0 600 210" role="img"
            aria-label="Evolucion financiera por periodo">

            {[0, 1, 2, 3, 4].map(i => {
              const value = min + range * i / 4

              return (
                <g key={i}>
                  <line x1="90" x2="570"
                    y1={y(value)} y2={y(value)}
                    stroke="#dce5ed" />
                  <text x="82" y={y(value) + 4}
                    textAnchor="end" fontSize="10"
                    fill="currentColor">
                    {money(value)}
                  </text>
                </g>
              )
            })}

            {series.map(item => (
              <g key={item.key}>
                <polyline
                  points={values.map((v, i) =>
                    `${x(i)},${y(v[item.key] ?? 0)}`
                  ).join(' ')}
                  fill="none"
                  stroke={item.color}
                  strokeWidth="2.5"
                  strokeLinejoin="round"
                />

                {values.map((v, i) => (
                  <circle key={i}
                    cx={x(i)}
                    cy={y(v[item.key] ?? 0)}
                    r="3" fill={item.color}>
                    <title>
                      {v.periodo}: {item.label}: {money(v[item.key] ?? 0)}
                    </title>
                  </circle>
                ))}
              </g>
            ))}

            {values.map((v, i) =>
              (i === 0 || i === values.length - 1 ||
                i % Math.max(1, Math.ceil(values.length / 5)) === 0) && (
                <text key={i}
                  x={x(i)} y="192"
                  fontSize="9"
                  textAnchor="middle"
                  fill="currentColor">
                  {v.periodo}
                </text>
              )
            )}
          </svg>

          <div className="a1-pareto-legend">
            {series.map(item => (
              <span key={item.key}>
                <i style={{
                  display: 'inline-block',
                  width: 10,
                  height: 10,
                  background: item.color,
                  borderRadius: 3,
                }} />
                {item.label}
              </span>
            ))}
          </div>

          <details>
            <summary>Ver tabla de datos</summary>
            <div className="a1-table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Periodo</th>
                    <th>Ventas brutas</th>
                    <th>Reembolsos</th>
                    <th>Ingresos netos</th>
                  </tr>
                </thead>
                <tbody>
                  {values.map((v, i) => (
                    <tr key={i}>
                      <td>{v.periodo}</td>
                      <td>{money(v.ventas ?? 0)}</td>
                      <td>{money(v.reembolsos ?? 0)}</td>
                      <td>{money(v.ingresos)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </section>
  )
}

function DemandHeatmap({ data }: { data?: HeatPoint[] }) {
  const days = ['Lun', 'Mar', 'Mi\u00e9', 'Jue', 'Vie', 'S\u00e1b', 'Dom']
  const values = data ?? []
  const hours = Array.from(
    new Set(values.map(v => v.hora))
  ).sort((a, b) => a - b)

  const max = Math.max(1, ...values.map(v => v.vendidos))

  return (
    <section className="card a1-chart">
      <h3>Demanda por d&iacute;a y hora</h3>
      <p>Identifica los horarios con mayor venta de tiquetes.</p>

      {!values.length ? (
        <EmptyChart pending={!data} />
      ) : (
        <div className="a1-table-scroll">
          <table className="a1-heatmap">
            <caption>Tiquetes vendidos por horario</caption>
            <thead>
              <tr>
                <th scope="col">Hora</th>
                {days.map(d => (
                  <th scope="col" key={d}>{d}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {hours.map(h => (
                <tr key={h}>
                  <th scope="row">
                    {String(h).padStart(2, '0')}:00
                  </th>
                  {days.map((d, i) => {
                    const value = values.find(
                      v => v.dia === i + 1 && v.hora === h
                    )?.vendidos

                    return (
                      <td key={d} style={{
                        backgroundColor:
                          `rgba(57,125,180,${(value ?? 0) / max * 0.35})`,
                      }}>
                        {value ?? '\u2014'}
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

function RefundChart({ data }: { data?: RefundPoint[] }) {
  const values = data ?? []
  const total = values.reduce((sum, v) => sum + v.cantidad, 0)
  const colors = ['#397db4', '#80b7d3', '#dce5ed']

  let offset = 0

  const segments = values.map((v, i) => {
    const start = offset
    offset += total ? v.cantidad / total * 100 : 0

    return `${colors[i % colors.length]} ${start}% ${offset}%`
  })

  return (
    <section className="card a1-chart">
      <h3>Distribuci&oacute;n de reembolsos</h3>
      <p>Cancelaciones por porcentaje de devoluci&oacute;n.</p>

      {!values.length || !total ? (
        <EmptyChart pending={!data} />
      ) : (
        <>
          <div className="a1-donut" aria-hidden="true"
            style={{
              background: `conic-gradient(${segments.join(',')})`,
            }}>
            <div>{total}</div>
          </div>

          <table>
            <thead>
              <tr><th>Tramo</th><th>Cancelaciones</th></tr>
            </thead>
            <tbody>
              {values.map((v, i) => (
                <tr key={i}>
                  <td>{v.tramo}</td>
                  <td>{v.cantidad}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  )
}

function PaymentFunnel({ data }: { data?: PaymentStage[] }) {
  const values = data ?? []
  const max = Math.max(1, ...values.map(v => v.cantidad))

  return (
    <section className="card a1-chart">
      <h3>Embudo de pagos</h3>
      <p>Compras registradas y etapas del proceso de pago.</p>

      {!values.length ? (
        <EmptyChart pending={!data} />
      ) : (
        <table>
          <thead>
            <tr><th>Etapa</th><th>Compras</th></tr>
          </thead>
          <tbody>
            {values.map((v, i) => (
              <tr key={i}>
                <td>
                  {v.etapa}
                  <div className="a1-track" aria-hidden="true">
                    <div style={{
                      width: `${v.cantidad / max * 100}%`,
                    }} />
                  </div>
                </td>
                <td>{v.cantidad}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

export function IndicadoresGraficas({
  metrics,
}: {
  metrics?: Partial<AdvancedMetrics>
}) {
  return (
    <div className="a1-chart-grid">
      <SalesTrend data={metrics?.tendencia} />
      <DemandHeatmap data={metrics?.demandaHoraria} />
      <RefundChart data={metrics?.reembolsos} />
      <PaymentFunnel data={metrics?.pagos} />
    </div>
  )
}
