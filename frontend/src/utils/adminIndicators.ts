export type IndicatorGrouping = 'dia' | 'semana' | 'mes'

export type IndicatorDecimal = string | number

export type IndicatorQuery = {
  desde: string
  hasta: string
  id_ruta?: string
  id_bus?: string
  id_conductor?: string
  agrupacion?: IndicatorGrouping
}

export type IndicatorAmounts = {
  ventas_brutas: IndicatorDecimal
  reembolsos: IndicatorDecimal
  ingresos_netos: IndicatorDecimal
  vendidos: number
}

export type IndicatorRoute = IndicatorAmounts & {
  id: number
  nombre: string
}

export type IndicatorPeriod = IndicatorAmounts & {
  periodo: string
}

export type IndicatorQuality = Record<
  'D1' | 'D2' | 'D3' | 'D4' | 'D5' | 'D6',
  number
>

export type IndicatorAlert = {
  id: string
  titulo: string
  count: number
  estado: 'ok' | 'warning' | 'danger'
  mensaje: string
}

export type IndicatorTrip = {
  id_viaje: number
  capacidad: number
  ocupadas: number
  proximo: boolean
}

export type IndicatorHourlyDemand = {
  dia: number
  hora: number
  vendidos: number
}

export type IndicatorRefund = {
  tramo: '90%' | '50%' | '0%'
  cantidad: number
}

export type IndicatorPaymentStage = {
  etapa: string
  cantidad: number
}

export type IndicatorParetoRoute = {
  origen: string
  destino: string
  vendidos: number
  acumulado: IndicatorDecimal
}

export type AdminIndicators = IndicatorAmounts & {
  ingreso_promedio_por_viaje: IndicatorDecimal
  ocupacion_porcentaje: IndicatorDecimal
  tiquetes_vendidos: number
  capacidad_total: number
  asientos_ocupados: number
  ocupacion_por_viaje: IndicatorTrip[]
  viajes_proximos: number
  baja_ocupacion: number
  cancelaciones: number
  porcentaje_cancelaciones: IndicatorDecimal
  demanda_por_ruta: IndicatorRoute[]
  pareto_rutas: IndicatorParetoRoute[]
  demanda_horaria: IndicatorHourlyDemand[]
  distribucion_reembolsos: IndicatorRefund[]
  compras_creadas: number
  compras_pagadas: number
  conversion_compras: IndicatorDecimal
  embudo_pagos: IndicatorPaymentStage[]
  desglose_temporal: IndicatorPeriod[]
  calidad_datos: IndicatorQuality
  alertas: IndicatorAlert[]
}

export function indicatorsPath(query: IndicatorQuery): string {
  const params = new URLSearchParams({
    desde: query.desde,
    hasta: query.hasta,
    agrupacion: query.agrupacion ?? 'dia',
  })

  for (const key of [
    'id_ruta',
    'id_bus',
    'id_conductor',
  ] as const) {
    const value = query[key]

    if (value) params.set(key, value)
  }

  return '/venta/admin/indicadores?' + params.toString()
}
