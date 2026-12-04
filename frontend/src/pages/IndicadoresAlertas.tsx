import { ShieldCheck, AlertTriangle, Clock } from 'lucide-react'

const rules = [
  { id: 'D1', title: 'Compras pendientes con pago aprobado' },
  { id: 'D2', title: 'Pagos aprobados duplicados' },
  { id: 'D3', title: 'Tiquetes duplicados por viaje y silla' },
  { id: 'D4', title: 'Reservas confirmadas de tiquetes cancelados' },
  { id: 'D5', title: 'Totales de compra descuadrados' },
  { id: 'D6', title: 'Compras pagadas sin pago aprobado' },
] as const

export type QualityMetrics = Partial<
  Record<typeof rules[number]['id'], number>
>

export function IndicadoresAlertas({
  metrics,
}: {
  metrics?: QualityMetrics
}) {
  return (
    <section className="card indicadores-panel">
      <h2>Calidad de datos</h2>
      <p>Comprobaciones de integridad del sistema.</p>

      <div className="a1-alert-list">
        {rules.map(rule => {
          const count = metrics?.[rule.id]

          const known = typeof count === 'number'
            && Number.isInteger(count) && count >= 0

          const state = !known
            ? 'pending'
            : count === 0
              ? 'ok'
              : rule.id === 'D4'
                ? 'warning'
                : 'danger'

          const Icon = state === 'pending'
            ? Clock
            : state === 'ok'
              ? ShieldCheck
              : AlertTriangle

          return (
            <article className="a1-alert-row" key={rule.id}>
              <div className={'a1-alert-icon ' + state}>
                <Icon size={22} aria-hidden="true" />
              </div>

              <div className="a1-alert-copy">
                <strong>{rule.title}</strong>
                <small>Regla {rule.id}</small>
              </div>

              <span className={'a1-alert-status ' + state}>
                {!known
                  ? 'Pendiente'
                  : count === 0
                    ? 'Sin incidencias'
                    : `${count} incidencias`}
              </span>
            </article>
          )
        })}
      </div>
    </section>
  )
}
