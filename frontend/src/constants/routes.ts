/**
 * M?dulo: routes
 * Autor: [pendiente]
 * Descripci?n: Constantes de rutas hash y destinos de autenticaci?n compartidos.
 */
export const ROUTES = {
  inicio: '#inicio',
  destinos: '#destinos',
  ingresar: '#ingresar',
  registro: '#registro',
  recuperarContrasena: '#recuperar-contrasena',
  sesion: '#sesion',
  cuenta: '#cuenta',
  perfil: '#perfil',
  comprar: '#comprar',
  admin: '#admin',
} as const

export type RouteKey = keyof typeof ROUTES
export type RouteHash = (typeof ROUTES)[RouteKey]

/** Ruta de destino tras autenticaci?n exitosa (login y registro). */
export const AUTH_REDIRECT_URL = `/${ROUTES.sesion}`

/** Rutas del flujo de autenticaci?n (renderizan la vista de auth). */
export const AUTH_ROUTE_KEYS = ['ingresar', 'registro', 'recuperarContrasena'] as const
