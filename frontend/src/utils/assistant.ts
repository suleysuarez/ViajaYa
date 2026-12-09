/* =============================================================================
   Cupo del asistente (el backend decide los límites; aquí solo se muestran).
   GET /asistente/cupo devuelve las ventanas "hora" y "dia" con usadas, límite,
   restantes y los segundos que faltan para recuperar cupo.
   ============================================================================= */

import type { Cupo } from '../services/api'

/** Texto corto para una espera: «45 s», «12 min», «2 h 5 min». */
export function waitText(seconds: number): string {
  const total = Math.max(0, Math.ceil(seconds))

  if (total < 60) return `${total} s`

  const minutes = Math.ceil(total / 60)

  if (minutes < 60) return `${minutes} min`

  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60

  return rest ? `${hours} h ${rest} min` : `${hours} h`
}

/** Ventana agotada: la que no tiene consultas restantes (la diaria pesa más). */
export function exhaustedWindow(cupo: Cupo): 'hora' | 'dia' | null {
  if (cupo.dia.restantes <= 0) return 'dia'
  if (cupo.hora.restantes <= 0) return 'hora'

  return null
}

const plural = (n: number) => (n === 1 ? '1 consulta' : `${n} consultas`)

/** Explica que los cupos por hora y por día son límites independientes. */
export function quotaText(cupo: Cupo): string {
  return `Puedes hacer ${plural(cupo.hora.restantes)} más durante esta hora y ${plural(cupo.dia.restantes)} más en total hoy.`
}

/** Mensaje cuando el cupo se agotó, con el tiempo de espera que informa el backend. */
export function quotaExhaustedText(cupo: Cupo): string {
  const which = exhaustedWindow(cupo)

  if (which === 'dia') {
    return `Alcanzaste el límite de consultas de hoy. Podrás volver a preguntar en ${waitText(cupo.dia.reinicia_en_segundos)}.`
  }

  if (which === 'hora') {
    return `Alcanzaste el límite de consultas por hora. Podrás volver a preguntar en ${waitText(cupo.hora.reinicia_en_segundos)}.`
  }

  return quotaText(cupo)
}
