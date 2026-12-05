import { money } from '../utils/format'

type TrendPoint = {
  periodo: string
  ingresos: number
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
  const min = Math.min(0, ...values.map(v => v.ingresos))
  const max = Math.max(0, ...values.map(v => v.ingresos))
  const range = max - min || 1

  const points = values.map((v, i) => ({
    x: 25 + i * 550 / Math.max(1, values.length - 1),
    y: 170 - (v.ingresos - min) * 140 / range,
  }))

  return (
    <section className="card a1-chart">
      <h3>Evoluci&oacute;n de ventas</h3>
      <p>Ingresos netos durante el per&iacute;odo.</p>

      {!values.length ? (
        <EmptyChart pending={!data} />
      ) : (
        <>
          <svg viewBox="0 0 600 200" aria-hidden="true">
            {[30, 65, 100, 135, 170].map(y => (
              <line key={y} x1="25" x2="575"
                y1={y} y2={y} stroke="#dce5ed" />
            ))}

            <polyline
              points={points.map(p => `${p.x},${p.y}`).join(' ')}
              fill="none"
              stroke="#397db4"
              strokeWidth="3"
              strokeLinejoin="round"
            />

            {points.map((p, i) => (
              <circle key={i} cx={p.x} cy={p.y}
                r="3" fill="#397db4" />
            ))}
          </svg>

          <details>
            <summary>Ver tabla de datos</summary>
            <table>
              <thead>
                <tr><th>Per&iacute;odo</th><th>Ingresos</th></tr>
              </thead>
              <tbody>
                {values.map((v, i) => (
                  <tr key={i}>
                    <td>{v.periodo}</td>
                    <td>{money(v.ingresos)}</td>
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
