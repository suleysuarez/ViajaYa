import { RefreshCw } from 'lucide-react'

export function ModuleLoadingPill({ loading }: { loading: boolean }) {
  if (!loading) return null
  return (
    <span className="module-loading-pill" role="status" aria-live="polite">
      <RefreshCw size={13} className="module-loading-spinner" aria-hidden="true" />
      Actualizando datos…
    </span>
  )
}

export function TableSkeleton({ columns = 6, rows = 5 }: { columns?: number; rows?: number }) {
  return (
    <div className="module-table-skeleton card" role="status" aria-label="Cargando registros">
      <div className="module-skeleton-table-head" style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}>
        {Array.from({ length: columns }, (_, i) => <span key={i} />)}
      </div>
      {Array.from({ length: rows }, (_, row) => (
        <div className="module-skeleton-table-row" key={row} style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}>
          {Array.from({ length: columns }, (_, col) => <span key={col} className={col === 0 ? 'is-short' : ''} />)}
        </div>
      ))}
      <span className="gestion-sr-only">Cargando información…</span>
    </div>
  )
}

export function KpiSkeletonGrid() {
  return (
    <div className="module-kpi-skeleton" role="status" aria-label="Cargando indicadores">
      <div className="module-kpi-skeleton-grid">
        {Array.from({ length: 4 }, (_, i) => (
          <div className="module-kpi-skeleton-card card" key={i}>
            <span className="module-shimmer-line is-label" />
            <span className="module-shimmer-line is-value" />
            <span className="module-shimmer-line is-foot" />
          </div>
        ))}
      </div>
      <div className="module-chart-skeleton-grid">
        <div className="module-chart-skeleton card"><span className="module-shimmer-line is-label" /><span className="module-chart-placeholder" /></div>
        <div className="module-chart-skeleton card"><span className="module-shimmer-line is-label" /><span className="module-chart-placeholder is-compact" /></div>
      </div>
      <span className="gestion-sr-only">Cargando métricas y gráficas…</span>
    </div>
  )
}

export function BusCardSkeleton() {
  return (
    <div className="bus-card-grid" role="status" aria-label="Cargando flota">
      {Array.from({ length: 6 }, (_, index) => (
        <article className="bus-fleet-card bus-fleet-card-skeleton" key={index}>
          <div className="bus-fleet-card-top">
            <span className="module-shimmer-line is-value" />
            <span className="module-shimmer-line is-label" />
          </div>
          <span className="module-shimmer-line is-label" />
          <span className="module-shimmer-line is-label" />
          <div className="bus-fleet-actions">
            <span className="module-shimmer-line is-label" />
            <span className="module-shimmer-line is-label" />
          </div>
        </article>
      ))}
      <span className="gestion-sr-only">Cargando tarjetas de buses…</span>
    </div>
  )
}
