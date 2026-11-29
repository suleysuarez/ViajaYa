import type { Search, Trip, Seat, Purchase } from '../types/travel'
// Only /health is currently mounted on develop. Activate operations after verifying their schemas.
export const apiBase = (import.meta.env.VITE_API_BASE_URL || '').replace(
  /\/$/,
  '',
)
export async function health(signal?: AbortSignal): Promise<boolean> {
  if (!apiBase) return false
  const response = await fetch(apiBase + '/health', { signal })
  return response.ok && (await response.json()).status === 'ok'
}
async function pending<T>(area: string): Promise<T> {
  throw new Error('La API de ' + area + ' está pendiente de integración.')
}
export const travelApi = {
  search: (query: Search) =>
    pending<Trip[]>('búsqueda de viajes para ' + query.origin),
  seats: () => pending<Seat[]>('sillas'),
  orders: () => pending<Purchase[]>('compras'),
  admin: () => pending<Record<string, number>>('administración'),
  assistant: () =>
    pending<{ message: string; remaining: number }>('asistencia'),
}
export type AuthenticatedUser = {
  clerk_id: string
  rol: 'ADMIN' | 'CLIENTE'
}

export async function getAuthenticatedUser(
  getToken: () => Promise<string | null>,
  signal?: AbortSignal,
): Promise<AuthenticatedUser> {
  const token = await getToken()

  if (!token) {
    throw new Error('No hay una sesión activa')
  }

  const response = await fetch(
    apiBase + '/acceso/auth/me',
    {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
      },
      signal,
    },
  )

  if (!response.ok) {
    throw new Error(`Error de autenticación: ${response.status}`)
  }

  return response.json()
}