import { IndicadoresBoxplot } from './IndicadoresBoxplot'
import type {
  AdminIndicators,
  IndicatorDecimal,
} from '../utils/adminIndicators'

import { BarChart3 } from 'lucide-react'
import './indicadores-estadisticas.css'

const variables = [
  ['valor_tiquete', 'Valor del tiquete', 'COP'],
  ['ocupacion_viaje', 'Ocupacion por viaje', '%'],
  ['pasajeros_compra', 'Pasajeros por compra', 'personas'],
  ['tiempo_pago', 'Tiempo de pago', 'min'],
  ['anticipacion_cancelacion', 'Anticipacion de cancelacion', 'h'],
  ['puntos_compra', 'Puntos por compra', 'puntos'],
  ['consultas_usuario', 'Consultas por usuario', 'consultas'],
] as const

function format(value: IndicatorDecimal | null | undefined) {
  if (value == null) return 'No disponible'

  const n = Number(value)

  return Number.isFinite(n)
    ? n.toLocaleString('es-CO', {
        maximumFractionDigits: 2,
      })
    : 'No disponible'
}

export function IndicadoresHistogramas({
  metrics,
}: {
  metrics: AdminIndicators
}) {
  const data = metrics.estadisticas_descriptivas

  if (!data) return null

  return (
    <section
      className="a1-statistics"
      aria-label="Distribuciones estadisticas"
    >
      <header className="a1-statistics-title">
        <h2>Distribuciones estadisticas</h2>
        <p>
          Analisis descriptivo calculado por el servidor.
          Desviacion estandar muestral.
        </p>
      </header>

      <div className="a1-stat-grid">
        {variables.map(([key, title, unit]) => {
          const stats = data[key]

          const max = Math.max(
            1,
            ...(stats?.histograma ?? []).map(h => h.cantidad),
          )

          const values = stats ? [
            ['Media', stats.media],
            ['Mediana', stats.mediana],
            ['Desviacion estandar', stats.desviacion_estandar],
            ['Minimo', stats.minimo],
            ['Maximo', stats.maximo],
            ['Percentil 25', stats.p25],
            ['Percentil 75', stats.p75],
            ['Percentil 90', stats.p90],
          ] as const : []

          return (
            <article
              className="card a1-stat-card"
              key={key}
            >
              <header className="a1-stat-heading">
                <div className="a1-stat-icon">
                  <BarChart3 size={23} aria-hidden="true" />
                </div>
                <div>
                  <h3>{title}</h3>
                  <p>
                    Unidad: {unit}
                    {stats && ' | n = ' + stats.n}
                  </p>
                </div>
              </header>

              {key === 'consultas_usuario' && (
                <p className="a1-hist-note">
                  Alcance global. Historial de uso limitado a 24 horas.
                </p>
              )}

              {!stats ? (
                <p>Estadistica no disponible.</p>
              ) : stats.n === 0 ? (
                <p>Sin observaciones en el periodo seleccionado.</p>
              ) : (
                <>
                  {stats.muestra_insuficiente && (
                    <p className="a1-stat-warning">
                      Muestra insuficiente (n menor que 5).
                      Interpretar con precaucion.
                    </p>
                  )}

                  <dl className="a1-stat-values">
                    {values.map(([label, value]) => (
                      <div key={label}>
                        <dt>{label}</dt>
                        <dd>{format(value)}</dd>
                      </div>
                    ))}
                  </dl>

                  {(key === 'valor_tiquete' ||
                    key === 'ocupacion_viaje') && (
                    <IndicadoresBoxplot
                      stats={stats}
                      title={title}
                    />
                  )}

                  <h4>Histograma de frecuencia</h4>

                  <div className="a1-histogram">
                    {stats.histograma.map((h, i) => {
                      const last = i === stats.histograma.length - 1

                      const interval =
                        '[' + format(h.desde) + ', ' +
                        format(h.hasta) + (last ? ']' : ')')

                      return (
                        <div
                          key={i}
                          className="a1-hist-row"
                        >
                          <span>{interval}</span>

                          <div
                            className="a1-hist-track"
                            aria-hidden="true"
                          >
                            <div
                              className="a1-hist-bar"
                              style={{
                                width: (100 * h.cantidad / max) + '%',
                              }}
                            />
                          </div>

                          <strong>
                            {h.cantidad}
                            <span className="a1-sr-only">
                              {' observaciones'}
                            </span>
                          </strong>
                        </div>
                      )
                    })}
                  </div>
                </>
              )}
            </article>
          )
        })}
      </div>
    </section>
  )
}
