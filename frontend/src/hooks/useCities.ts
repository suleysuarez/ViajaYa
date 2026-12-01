import { useEffect, useState } from 'react'
import { travelApi } from '../services/api'

/** Ciudades sugeridas, tomadas de las rutas del backend (/programacion/rutas). */
export function useCities(fallback: string[] = [], enabled = true) {
  const [cities, setCities] = useState<string[]>(fallback)

  useEffect(() => {
    if (!enabled) return

    const controller = new AbortController()

    travelApi
      .cities(controller.signal)
      .then((list) => {
        if (!controller.signal.aborted && list.length) setCities(list)
      })
      .catch(() => {
        /* sin conexión: se mantienen las sugerencias de respaldo (si las hay) */
      })

    return () => controller.abort()
  }, [enabled])

  return cities
}