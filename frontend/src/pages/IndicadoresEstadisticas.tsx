import type { AdminIndicators } from '../utils/adminIndicators'
import { money } from '../utils/format'
import {
  Bus, Wallet, Ban, Users, MessageSquare,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import './indicadores-estadisticas.css'

type Value = string | number | null | undefined

type Metric = {
  label: string
  value: Value
  unit?: string
  currency?: boolean
}

function formatValue(metric: Metric) {
  if (metric.value == null) return 'No disponible'

  const n = Number(metric.value)

  if (!Number.isFinite(n)) return 'No disponible'

  if (metric.currency) return money(n)

  return n.toLocaleString('es-CO', {
    maximumFractionDigits: 2,
  }) + (metric.unit ? ' ' + metric.unit : '')
}

function StatisticsCard({
  title,
  description,
  icon: Icon,
  values,
  insufficient = false,
}: {
  title: string
  description: string
  icon: LucideIcon
  values: Metric[]
  insufficient?: boolean
}) {
  return (
    <article className="card a1-stat-card">
      <header className="a1-stat-heading">
        <div className="a1-stat-icon">
          <Icon size={23} aria-hidden="true" />
        </div>
        <div>
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
      </header>

      {insufficient && (
        <p className="a1-stat-warning">
          Muestra insuficiente para algunas estadisticas.
        </p>
      )}

      <dl className="a1-stat-values">
        {values.map(metric => (
          <div key={metric.label}>
            <dt>{metric.label}</dt>
            <dd>{formatValue(metric)}</dd>
          </div>
        ))}
      </dl>
    </article>
  )
}

export function IndicadoresEstadisticas({
  metrics,
}: {
  metrics: AdminIndicators
}) {
  const o = metrics.operacion
  const v = metrics.estadisticas_ventas
  const c = metrics.estadisticas_cancelaciones
  const k = metrics.estadisticas_clientes
  const s = metrics.estadisticas_asistente

  return (
    <section
      className="a1-statistics"
      aria-label="Estadisticas avanzadas"
    >
      <header className="a1-statistics-title">
        <h2>Estadisticas avanzadas</h2>
        <p>
          Indicadores calculados por el servidor para
          el periodo seleccionado.
        </p>
      </header>

      <div className="a1-stat-grid">

        <StatisticsCard
          title="Operacion"
          description="Viajes y ocupacion"
          icon={Bus}
          insufficient={o?.muestra_insuficiente}
          values={[
            { label: 'Viajes programados', value: o?.viajes_programados },
            { label: 'Viajes despachados', value: o?.viajes_despachados },
            { label: 'Cumplimiento de despacho', value: o?.cumplimiento_despacho, unit: '%' },
            { label: 'Ocupacion media', value: o?.ocupacion_media, unit: '%' },
            { label: 'Mediana de ocupacion', value: o?.ocupacion_mediana, unit: '%' },
            { label: 'Percentil 90 de ocupacion', value: o?.ocupacion_p90, unit: '%' },
            { label: 'Tamano de muestra', value: o?.muestra },
          ]}
        />

        <StatisticsCard
          title="Ventas y pagos"
          description="Comportamiento de las compras"
          icon={Wallet}
          insufficient={v?.muestra_insuficiente}
          values={[
            { label: 'Ticket promedio', value: metrics.ticket_promedio, currency: true },
            { label: 'Pasajeros por compra', value: v?.pasajeros_promedio },
            { label: 'Pagos aprobados', value: v?.pagos_aprobados },
            { label: 'Pagos rechazados', value: v?.pagos_rechazados },
            { label: 'Tasa de aprobacion', value: v?.tasa_aprobacion, unit: '%' },
            { label: 'Tiempo medio de pago', value: v?.tiempo_pago_media, unit: 'min' },
            { label: 'Mediana de tiempo de pago', value: v?.tiempo_pago_mediana, unit: 'min' },
            { label: 'Percentil 90 de tiempo de pago', value: v?.tiempo_pago_p90, unit: 'min' },
            { label: 'Tamano de muestra', value: v?.muestra_tiempo_pago },
          ]}
        />

        <StatisticsCard
          title="Cancelaciones"
          description="Reembolsos y anticipacion"
          icon={Ban}
          insufficient={c?.muestra_insuficiente}
          values={[
            { label: 'Cancelaciones', value: metrics.cancelaciones },
            { label: 'Tasa de cancelacion', value: metrics.tiquetes_vendidos > 0 ? metrics.porcentaje_cancelaciones : null, unit: '%' },
            { label: 'Total reembolsado', value: metrics.reembolsos, currency: true },
            { label: 'Porcentaje de reembolsos', value: c?.porcentaje_reembolsos, unit: '%' },
            { label: 'Anticipacion media', value: c?.anticipacion_media, unit: 'h' },
            { label: 'Mediana de anticipacion', value: c?.anticipacion_mediana, unit: 'h' },
            { label: 'Percentil 90 de anticipacion', value: c?.anticipacion_p90, unit: 'h' },
            { label: 'Tamano de muestra', value: c?.muestra },
          ]}
        />

        <StatisticsCard
          title="Clientes y fidelizacion"
          description="Actividad, recurrencia y puntos"
          icon={Users}
          insufficient={k?.muestra_insuficiente}
          values={[
            { label: 'Clientes activos', value: k?.activos },
            { label: 'Clientes nuevos', value: k?.nuevos },
            { label: 'Compras pagadas', value: k?.compras_pagadas },
            { label: 'Compras promedio por cliente', value: k?.compras_promedio },
            { label: 'Mediana de compras', value: k?.compras_mediana },
            { label: 'Recurrencia', value: k?.recurrencia, unit: '%' },
            { label: 'Puntos otorgados', value: k?.puntos_otorgados },
            { label: 'Puntos promedio por compra', value: k?.puntos_promedio_compra },
            { label: 'Saldo total de puntos', value: k?.saldo_puntos_total },
            { label: 'Saldo promedio de puntos', value: k?.saldo_puntos_media },
            { label: 'Mediana del saldo de puntos', value: k?.saldo_puntos_mediana },
          ]}
        />

        <StatisticsCard
          title="Asistente virtual"
          description="Uso global con retencion limitada"
          icon={MessageSquare}
          insufficient={s?.muestra_insuficiente}
          values={[
            { label: 'Solicitudes', value: s?.solicitudes },
            { label: 'Consultas realizadas', value: s?.consultas },
            { label: 'Solicitudes rechazadas', value: s?.rechazadas },
            { label: 'Usuarios unicos', value: s?.usuarios_unicos },
            { label: 'Consultas promedio por usuario', value: s?.consultas_media },
            { label: 'Mediana de consultas', value: s?.consultas_mediana },
            { label: 'Percentil 90 de consultas', value: s?.consultas_p90 },
            { label: 'Tasa de limite alcanzado', value: s?.tasa_limite, unit: '%' },
            { label: 'Conversaciones', value: s?.conversaciones },
            { label: 'Mensajes', value: s?.mensajes },
            { label: 'Mensajes por conversacion', value: s?.mensajes_promedio },
            { label: 'Retencion del registro de uso', value: s?.retencion_horas, unit: 'h' },
          ]}
        />

        {!s && (
          <div className="card a1-stat-card">
            <h3>Disponibilidad del asistente</h3>
            <p>
              Las estadisticas del asistente no estan
              disponibles actualmente. Los demas indicadores
              funcionan de manera independiente.
            </p>
          </div>
        )}

      </div>
    </section>
  )
}
