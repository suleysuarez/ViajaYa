import './indicadores-series.css'
import { useState } from 'react'
import type { AdminIndicators } from '../utils/adminIndicators'
import { money } from '../utils/format'

const opciones = [
  { key: 'viajes_programados', label: 'O1 - Viajes programados', unit: '' },
  { key: 'ocupacion_porcentaje', label: 'O3 - Ocupacion ponderada', unit: '%' },
  { key: 'cumplimiento_despacho', label: 'O4 - Cumplimiento de despacho', unit: '%' },
  { key: 'conversion_compras', label: 'V2 - Conversion de compras', unit: '%' },
  { key: 'ticket_promedio', label: 'V5 - Ticket promedio', unit: 'COP' },
  { key: 'tasa_aprobacion', label: 'V8 - Tasa de aprobacion', unit: '%' },
  { key: 'porcentaje_cancelaciones', label: 'C1 - Tasa de cancelacion', unit: '%' },
  { key: 'clientes_activos', label: 'K1 - Clientes activos', unit: '' },
  { key: 'clientes_nuevos', label: 'K4 - Clientes nuevos', unit: '' },
  { key: 'puntos_otorgados', label: 'K5 - Puntos otorgados', unit: '' },
  { key: 'consultas', label: 'S1 - Consultas del asistente', unit: '' },
  { key: 'tasa_limite', label: 'S3 - Tasa de limite alcanzado', unit: '%' },
] as const

export function IndicadoresSeries({
  metrics,
}: {
  metrics: AdminIndicators
}) {
  const [key, setKey] = useState<string>('viajes_programados')

  const opcion = opciones.find(o => o.key === key) ?? opciones[0]

  const asistente = key === 'consultas' || key === 'tasa_limite'

  const source = asistente
    ? metrics.serie_asistente ?? []
    : metrics.desglose_temporal ?? []

  const values = source.map(item => {
    const raw = (item as Record<string, unknown>)[key]

    return {
      periodo: item.periodo,
      value: raw == null || !Number.isFinite(Number(raw))
        ? null
        : Number(raw),
    }
  })

  const valid = values.filter(v => v.value !== null)

  const max = Math.max(
    opcion.unit === '%' ? 100 : 1,
    ...valid.map(v => v.value ?? 0),
  )

  const x = (i: number) =>
    90 + i * 480 / Math.max(1, values.length - 1)

  const y = (v: number) => 170 - v / max * 135

  const format = (v: number | null) => {
    if (v === null) return 'No disponible'
    if (opcion.unit === 'COP') return money(v)

    return v.toLocaleString('es-CO', {
      maximumFractionDigits: 2,
    }) + (opcion.unit ? ' ' + opcion.unit : '')
  }

  return (
    <section className="card a1-chart a1-series-card">
      <header className="a1-series-heading">
        <h3>Evoluci&oacute;n de indicadores</h3>
        <p>Comportamiento durante el periodo seleccionado.</p>
      </header>

      <div className="a1-series-toolbar">
      <label className="a1-series-select">
        Indicador
        <select
          value={key}
          onChange={e => setKey(e.target.value)}
        >
          {opciones.map(o => (
            <option key={o.key} value={o.key}>
              {o.label}
            </option>
          ))}
        </select>
      </label>

        <div className="a1-series-summary">
          <span>Ultimo valor disponible</span>
          <strong>
            {format(valid[valid.length - 1]?.value ?? null)}
          </strong>
        </div>
      </div>

      {asistente && (
        <p>
          Serie diaria global. Solo incluye registros
          disponibles de las ultimas 24 horas.
        </p>
      )}

      {key === 'porcentaje_cancelaciones' && (
        <p>
          Cancelaciones por fecha de cancelacion divididas
          por ventas del mismo periodo.
          Puede superar el 100%.
        </p>
      )}

      {!valid.length ? (
        <div className="a1-chart-empty">
          No hay datos disponibles para este indicador.
        </div>
      ) : (
        <svg className="a1-series-svg" viewBox="0 0 600 210"
          role="img"
          aria-label={opcion.label}>

          {[0, 1, 2, 3, 4].map(i => {
            const value = max * i / 4

            return (
              <g key={i}>
                <line x1="90" x2="570"
                  y1={y(value)} y2={y(value)}
                  stroke="#dce5ed" />

                <text x="82" y={y(value) + 4}
                  fontSize="10"
                  textAnchor="end"
                  fill="currentColor">
                  {format(value)}
                </text>
              </g>
            )
          })}

          {values.map((v, i) => {
            const previous = values[i - 1]

            return v.value !== null &&
              previous &&
              previous.value !== null ? (
                <line key={i}
                  x1={x(i - 1)}
                  y1={y(previous.value)}
                  x2={x(i)}
                  y2={y(v.value)}
                  stroke="#397db4"
                  strokeWidth="2.5" />
              ) : null
          })}

          {values.map((v, i) =>
            v.value !== null && (
              <circle key={i}
                cx={x(i)} cy={y(v.value)}
                r="3" fill="#397db4">
                <title>
                  {v.periodo}: {format(v.value)}
                </title>
              </circle>
            )
          )}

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
      )}

      {values.length > 0 && (
        <details>
          <summary>Ver tabla de datos</summary>

          <div className="a1-table-scroll">
            <table aria-label={opcion.label}>
              <thead>
                <tr>
                  <th scope="col">Periodo</th>
                  <th scope="col">Valor</th>
                </tr>
              </thead>
              <tbody>
                {values.map(v => (
                  <tr key={v.periodo}>
                    <td>{v.periodo}</td>
                    <td>{format(v.value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </section>
  )
}
