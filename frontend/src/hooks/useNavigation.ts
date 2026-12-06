/**
 * Módulo: useNavigation
 * Autor: [pendiente]
 * Descripción: Sincronización de rutas por hash y path en ViajaYa.
 * Modificado por: Antigravity
 */
import { useEffect, useState } from 'react'
import { ROUTES } from '../constants/routes'

const AUTH_PATHS = [
  ROUTES.ingresar.slice(1),
  ROUTES.registro.slice(1),
  ROUTES.recuperarContrasena.slice(1),
] as const

export function useNavigation() {
  const current = () => {
    const hash = location.hash.slice(1).split('?')[0]
    const path = location.pathname.split('/')[1]

    if (AUTH_PATHS.includes(hash as (typeof AUTH_PATHS)[number])) {
      history.replaceState(null, '', '/' + hash)
      return hash
    }

    if (hash) {
      if (AUTH_PATHS.includes(path as (typeof AUTH_PATHS)[number])) {
        history.replaceState(null, '', '/' + location.hash)
      }
      return hash
    }

    if (AUTH_PATHS.includes(path as (typeof AUTH_PATHS)[number])) {
      return path
    }

    return 'inicio'
  }

  const [page, setPage] = useState(current)

  useEffect(() => {
    const update = () => {
      setPage(current())
      window.scrollTo(0, 0)
    }

    window.addEventListener('hashchange', update)
    window.addEventListener('popstate', update)

    return () => {
      window.removeEventListener('hashchange', update)
      window.removeEventListener('popstate', update)
    }
  }, [])

  return page
}