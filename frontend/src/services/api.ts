import type { Search, Trip, Seat, Purchase } from '../types/travel'
// Las fechas del servicio corresponden a la hora local de Colombia.
export const apiBase = (import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || '').replace(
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
export type Token=()=>Promise<string|null>
export type Cupo={restantes:number;limite:number;espera_segundos:number}
export async function apiRequest<T>(path:string,token?:Token,method='GET',body?:unknown):Promise<T>{
  if(!apiBase) throw new Error('Configura la dirección del backend de ViajaYa.')
  const jwt=await token?.()
  const headers:Record<string,string>={}
  if(jwt)headers.Authorization='Bearer '+jwt
  if(body!==undefined)headers['Content-Type']='application/json'
  const r=await fetch(apiBase+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body)})
  if(!r.ok){
    const e=await r.json().catch(()=>({}))
    const message=typeof e.detail==='string'?e.detail:e.mensaje||'No se pudo completar la operación.'
    throw new Error(message+(r.status===429?' Intenta en '+Math.ceil(Number(r.headers.get('Retry-After')||3600)/60)+' min.':''))
  }
  return r.json()
}
export const travelApi = {
  async search(query: Search): Promise<Trip[]> {
    if (!apiBase) throw new Error('Configura la dirección de la API para consultar viajes.')
    const params = new URLSearchParams({origen: query.origin.trim(), destino: query.destination.trim(), fecha: query.date, size:'100'})
    const viajes: Trip[] = []
    for (let page=1; ; page++) {
      params.set('page',String(page))
      const response=await fetch(apiBase+'/programacion/viajes?'+params)
      if(!response.ok) throw new Error('No se pudo consultar la programación. Intenta más tarde.')
      const rows: {id_viaje:number;origen:string;destino:string;salida:string;fecha_llegada_estimada:string;precio:number|string;placa:string;capacidad:number;sillas_disponibles:number}[]=await response.json()
      viajes.push(...rows.map(v=>({id:String(v.id_viaje),origin:v.origen,destination:v.destino,departure:Date.parse(v.salida+'-05:00'),arrival:Date.parse(v.fecha_llegada_estimada+'-05:00'),price:Number(v.precio),bus:v.placa,driver:'',capacity:v.capacidad,available:v.sillas_disponibles})))
      if(rows.length<100)return viajes
    }
  },
  async seats(id: string): Promise<Seat[]> {
    const response = await fetch(apiBase + '/programacion/viajes/' + encodeURIComponent(id) + '/sillas')
    if (!response.ok) throw new Error('No se pudieron cargar las sillas de este viaje.')
    const rows: {id_silla:number;numero_silla:number;categoria:string;recargo:string|number;estado:'LIBRE'|'RESERVADA'|'OCUPADA'}[] = await response.json()
    const states = { LIBRE:'Libre', RESERVADA:'Reservada', OCUPADA:'Ocupada' } as const
    return rows.map(s => ({id:s.id_silla,number:s.numero_silla, premium:s.categoria==='PREFERENCIAL', surcharge:Number(s.recargo), state:states[s.estado]}))
  },
  orders: () => pending<Purchase[]>('compras'),
  admin: () => pending<Record<string, number>>('administración'),
  assistant:(consulta:string,token?:Token)=>apiRequest<Cupo&{mensaje:string}>('/asistente/consultas',token,'POST',{consulta}),
  cupo:(token?:Token)=>apiRequest<Cupo>('/asistente/cupo',token),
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