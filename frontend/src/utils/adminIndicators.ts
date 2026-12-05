export type IndicatorGrouping = 'dia' | 'semana' | 'mes'

export type IndicatorDecimal = string | number

export type IndicatorQuery = {
  desde: string
  hasta: string
  id_ruta?: string
  id_bus?: string
  id_conductor?: string
  estado_viaje?: string
  estado_compra?: string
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

export type DescriptiveStatistics = {
  n: number
  media: IndicatorDecimal | null
  mediana: IndicatorDecimal | null
  desviacion_estandar: IndicatorDecimal | null
  minimo: IndicatorDecimal | null
  maximo: IndicatorDecimal | null
  p25: IndicatorDecimal | null
  p75: IndicatorDecimal | null
  p90: IndicatorDecimal | null
  muestra_insuficiente: boolean
  histograma: {
    desde: IndicatorDecimal
    hasta: IndicatorDecimal
    cantidad: number
  }[]
}

export type AdminIndicators = IndicatorAmounts & {
  serie_asistente?: {
    periodo: string
    solicitudes: number
    consultas: number
    rechazadas: number
    usuarios_unicos: number
    tasa_limite: IndicatorDecimal | null
  }[]

  estadisticas_descriptivas?: Record<
    string, DescriptiveStatistics | null
  >

  ticket_promedio?: IndicatorDecimal | null
  estadisticas_ventas?: {
    pasajeros_promedio: IndicatorDecimal | null
    pasajeros_por_compra: { pasajeros: number; compras: number }[]
    categorias: {
      categoria: string
      cantidad: number
      recargo_promedio: IndicatorDecimal | null
    }[]
    pagos_aprobados: number
    pagos_rechazados: number
    tasa_aprobacion: IndicatorDecimal | null
    tiempo_pago_media: IndicatorDecimal | null
    tiempo_pago_mediana: IndicatorDecimal | null
    tiempo_pago_p90: IndicatorDecimal | null
    muestra_tiempo_pago: number
    muestra_insuficiente: boolean
    compras_pendientes: {
      estado: string
      cantidad: number
      valor: IndicatorDecimal
      antiguedad_horas: IndicatorDecimal | null
    }[]
  }
  estadisticas_cancelaciones?: {
    porcentaje_reembolsos: IndicatorDecimal | null
    anticipacion_media: IndicatorDecimal | null
    anticipacion_mediana: IndicatorDecimal | null
    anticipacion_p90: IndicatorDecimal | null
    muestra: number
    muestra_insuficiente: boolean
    por_ruta: {
      id_ruta: number
      origen: string
      destino: string
      cantidad: number
      monto: IndicatorDecimal
    }[]
    recientes: {
      id_cancelacion: number
      fecha_cancelacion: string
      horas_anticipacion: number
      porcentaje_reembolso: number
      monto_reembolso: IndicatorDecimal
      id_ruta: number
      origen: string
      destino: string
    }[]
  }
  estadisticas_clientes?: {
    activos: number
    compras_pagadas: number
    compras_promedio: IndicatorDecimal | null
    compras_mediana: IndicatorDecimal | null
    distribucion_compras: { compras: number; clientes: number }[]
    recurrencia: IndicatorDecimal | null
    muestra_recurrencia: number
    nuevos: number
    puntos_otorgados: number
    puntos_promedio_compra: IndicatorDecimal | null
    saldo_puntos_total: number
    saldo_puntos_media: IndicatorDecimal | null
    saldo_puntos_mediana: IndicatorDecimal | null
    muestra_saldos: number
    muestra_insuficiente: boolean
  }
  estadisticas_asistente?: {
    solicitudes: number
    consultas: number
    rechazadas: number
    usuarios_unicos: number
    consultas_media: IndicatorDecimal | null
    consultas_mediana: IndicatorDecimal | null
    consultas_p90: IndicatorDecimal | null
    tasa_limite: IndicatorDecimal | null
    conversaciones: number
    mensajes: number
    mensajes_promedio: IndicatorDecimal | null
    muestra_insuficiente: boolean
    retencion_horas: number
    alcance: string
    historial_limitado: boolean
  } | null
  operacion?: {
    viajes_programados: number
    viajes_despachados: number
    cumplimiento_despacho: IndicatorDecimal | null
    ocupacion_media: IndicatorDecimal | null
    ocupacion_mediana: IndicatorDecimal | null
    ocupacion_p90: IndicatorDecimal | null
    muestra: number
    muestra_insuficiente: boolean
    ocupacion_por_ruta: {
      id_ruta: number
      origen: string
      destino: string
      viajes: number
      ocupacion_promedio: IndicatorDecimal | null
      muestra_insuficiente: boolean
    }[]
  }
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
    'estado_viaje',
    'estado_compra',
  ] as const) {
    const value = query[key]

    if (value) params.set(key, value)
  }

  return '/venta/admin/indicadores?' + params.toString()
}
