import type { AdminIndicators } from '../utils/adminIndicators'

type Point = {
  label: string
  value: number
}

function Distribution({
  title,
  data,
  unit = '',
}: {
  title: string
  data: Point[]
  unit?: string
}) {
  const max = Math.max(1, ...data.map(p => p.value))

  return (
    <section className="card a1-chart">
      <h3>{title}</h3>

      {!data.length ? (
        <div className="a1-chart-empty">
          No hay datos para el periodo seleccionado.
        </div>
      ) : (
        <div className="a1-table-scroll">
          <table aria-label={title}>
            <thead>
              <tr>
                <th scope="col">Grupo</th>
                <th scope="col">Valor</th>
              </tr>
            </thead>
            <tbody>
              {data.map((point, i) => (
                <tr key={i}>
                  <td>
                    {point.label}
                    <div className="a1-track" aria-hidden="true">
                      <div style={{
                        width: `${point.value / max * 100}%`,
                      }} />
                    </div>
                  </td>
                  <td>
                    {point.value.toLocaleString('es-CO', {
                      maximumFractionDigits: 2,
                    })}{unit}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export function IndicadoresDistribuciones({
  metrics,
}: {
  metrics: AdminIndicators
}) {
  const ocupacion = (metrics.operacion?.ocupacion_por_ruta ?? [])
    .filter(r => r.ocupacion_promedio != null &&
      !r.muestra_insuficiente)
    .map(r => ({
      label: `${r.origen} - ${r.destino}`,
      value: Number(r.ocupacion_promedio),
    }))

  const pasajeros = (
    metrics.estadisticas_ventas?.pasajeros_por_compra ?? []
  ).map(r => ({
    label: `${r.pasajeros} pasajero(s)`,
    value: r.compras,
  }))

  const clientes = (
    metrics.estadisticas_clientes?.distribucion_compras ?? []
  ).map(r => ({
    label: `${r.compras} compra(s)`,
    value: r.clientes,
  }))

  const cancelaciones = (
    metrics.estadisticas_cancelaciones?.por_ruta ?? []
  ).map(r => ({
    label: `${r.origen} - ${r.destino}`,
    value: r.cantidad,
  }))

  return (
    <section aria-label="Distribuciones adicionales">
      <h2>Distribuciones por grupo</h2>

      <p>
        La ocupacion por ruta requiere una muestra
        minima de cinco viajes.
      </p>

      <div className="a1-chart-grid">
        <Distribution
          title="Ocupacion promedio por ruta"
          data={ocupacion}
          unit=" %"
        />

        <Distribution
          title="Pasajeros por compra"
          data={pasajeros}
        />

        <Distribution
          title="Compras por cliente"
          data={clientes}
        />

        <Distribution
          title="Cancelaciones por ruta"
          data={cancelaciones}
        />
      </div>
    </section>
  )
}
