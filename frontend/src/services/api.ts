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
    const rows: {numero_silla:number;categoria:string;recargo:string|number;estado:'LIBRE'|'RESERVADA'|'OCUPADA'}[] = await response.json()
    const states = { LIBRE:'Libre', RESERVADA:'Reservada', OCUPADA:'Ocupada' } as const
    return rows.map(s => ({number:s.numero_silla, premium:s.categoria==='PREFERENCIAL', surcharge:Number(s.recargo), state:states[s.estado]}))
  },
  orders: () => pending<Purchase[]>('compras'),
  admin: () => pending<Record<string, number>>('administración'),
  assistant: () =>
    pending<{ message: string; remaining: number }>('asistencia'),
}
