// Modificado por: Suley.
import type { Search, Trip, Seat } from '../types/travel'
import { colombiaTime } from '../utils/format' 
// NUEVO
// Las fechas del servicio corresponden a la hora local de Colombia.
import { NETWORK_ERROR, translateIssue } from '../utils/errors'
export const apiBase = (import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || '').replace(
  /\/$/,
  '',
)
export async function health(signal?: AbortSignal): Promise<boolean> {
  if (!apiBase) return false
  const response = await fetch(apiBase + '/health', { signal })
  return response.ok && (await response.json()).status === 'ok'
}
export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly fieldErrors: Record<string, string> = {},
    public readonly code?: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

/** fetch que convierte los fallos de red en un ApiError (estado 0) en español. */
async function safeFetch(input: string, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(input, init)
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError(NETWORK_ERROR, 0)
  }
}

export type Token=()=>Promise<string|null>
export async function apiRequest<T>(path:string,token?:Token,method='GET',body?:unknown):Promise<T>{
  if(!apiBase) throw new Error('Configura la dirección del backend de ViajaYa.')
  const jwt=await token?.()
  const headers:Record<string,string>={}
  if(jwt)headers.Authorization='Bearer '+jwt
  if(body!==undefined)headers['Content-Type']='application/json'
  const r=await safeFetch(apiBase+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body)})
  if(!r.ok){
    const e=await r.json().catch(()=>({}))
    const fieldErrors: Record<string, string> = {}

    if (r.status === 422 && Array.isArray(e.detail)) {
      for (const issue of e.detail) {
        const field = Array.isArray(issue.loc)
          ? issue.loc[issue.loc.length - 1]
          : undefined

        if (typeof field === 'string' && typeof issue.msg === 'string') {
          fieldErrors[field] = issue.msg
        }
      }
    }

    // Formato propio del backend: { codigo, mensaje, detalle: [{ campo, mensaje }] }
    if (r.status === 422 && Array.isArray(e.detalle)) {
      for (const issue of e.detalle) {
        const field = Array.isArray(issue.campo)
          ? issue.campo[issue.campo.length - 1]
          : undefined

        if (typeof field === 'string' && typeof issue.mensaje === 'string') {
          fieldErrors[field] = translateIssue(issue.mensaje)
        }
      }
    }

    const message = typeof e.detail === 'string'
      ? e.detail
      : typeof e.mensaje === 'string'
        ? e.mensaje
        : r.status === 422
          ? 'Revisa los datos del formulario.'
          : 'No se pudo completar la operación.'

    throw new ApiError(
      message + (r.status === 429
        ? ' Intenta en ' + Math.ceil(Number(r.headers.get('Retry-After') || 3600) / 60) + ' min.'
        : ''),
      r.status,
      fieldErrors,
      typeof e.codigo === 'string' ? e.codigo : undefined,
    )
  }
  return r.json()
}

/** Descarga el comprobante PDF de una compra autenticada. */
export async function downloadPurchaseReceipt(id: number, token?: Token): Promise<void> {
  if (!apiBase) throw new Error('Configura la dirección del backend de ViajaYa.')
  const jwt = await token?.()
  const headers: Record<string, string> = {}
  if (jwt) headers.Authorization = 'Bearer ' + jwt

  const response = await safeFetch(
    apiBase + '/venta/compras/' + id + '/comprobante.pdf',
    { headers },
  )
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    const message = typeof error.detail === 'string'
      ? error.detail
      : typeof error.mensaje === 'string'
        ? error.mensaje
        : 'No se pudo descargar el tiquete.'
    throw new ApiError(message, response.status)
  }

  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'ViajaYa-CMP-' + String(id).padStart(6, '0') + '.pdf'
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export type PublicRoute = {
  id_ruta: number
  origen: string
  destino: string
  distancia_km: number
  duracion_estimada_min: number
  imagen_public_id?: string | null
  imagen_url?: string | null
}

export const travelApi = {
  async routes(): Promise<PublicRoute[]> {
    if (!apiBase) throw new Error('Configura la dirección de la API para consultar rutas.')
    const routes: PublicRoute[] = []
    for (let page = 1; ; page++) {
      const response = await safeFetch(
        apiBase + '/programacion/rutas?size=100&page=' + page,
      )
      if (!response.ok) throw new Error('No se pudieron consultar las rutas.')
      const rows: PublicRoute[] = await response.json()
      routes.push(...rows)
      if (rows.length < 100) return routes
    }
  },
  async search(query: Search): Promise<Trip[]> {
    if (!apiBase) throw new Error('Configura la dirección de la API para consultar viajes.')
    const params = new URLSearchParams({origen: query.origin.trim(), destino: query.destination.trim(), fecha: query.date, size:'100'})
    const viajes: Trip[] = []
    for (let page=1; ; page++) {
      params.set('page',String(page))
      const response=await  safeFetch(apiBase+'/programacion/viajes?'+params)
      if(!response.ok) throw new Error('No se pudo consultar la programación. Intenta más tarde.')
      const rows: {
        id_viaje: number
        origen: string
        destino: string
        salida: string
        fecha_llegada_estimada: string
        precio: number | string
        placa: string
        capacidad: number
        sillas_disponibles: number
        bus_imagen_public_id?: string | null
        bus_imagen_url?: string | null
      }[] = await response.json()
      viajes.push(...rows.map(v=>({id:String(v.id_viaje),origin:v.origen,destination:v.destino,departure:colombiaTime(v.salida),arrival:colombiaTime(v.fecha_llegada_estimada),price:Number(v.precio),bus:v.placa,driver:'',capacity:v.capacidad,available:v.sillas_disponibles,busImageUrl:v.bus_imagen_url ?? undefined,busImagePublicId:v.bus_imagen_public_id ?? undefined}))) // NUEVO: colombiaTime
      if(rows.length<100)return viajes
    }
  },
  async seats(id: string): Promise<Seat[]> {
    const response = await  safeFetch(apiBase + '/programacion/viajes/' + encodeURIComponent(id) + '/sillas')
    if (!response.ok) throw new Error('No se pudieron cargar las sillas de este viaje.')
    const rows: {id_silla:number;numero_silla:number;categoria:string;recargo:string|number;estado:'LIBRE'|'RESERVADA'|'OCUPADA'}[] = await response.json()
    const states = { LIBRE:'Libre', RESERVADA:'Reservada', OCUPADA:'Ocupada' } as const
    return rows.map(s => ({id:s.id_silla,number:s.numero_silla,category:s.categoria, premium:s.categoria==='PREFERENCIAL', surcharge:Number(s.recargo), state:states[s.estado]})) // NUEVO: category
  },
  // NUEVO: ciudades de la red de rutas, tomadas del backend
  async cities(signal?: AbortSignal): Promise<string[]> {
    if (!apiBase) throw new Error('Configura la dirección de la API para consultar las ciudades.')
    const found = new Set<string>()
    for (let page = 1; ; page++) {
      const response = await  safeFetch(apiBase + '/programacion/rutas?size=100&page=' + page, { signal })
      if (!response.ok) throw new Error('No se pudieron cargar las ciudades.')
      const rows: { origen: string; destino: string }[] = await response.json()
      rows.forEach(r => { if (r.origen) found.add(r.origen); if (r.destino) found.add(r.destino) })
      if (rows.length < 100) break
    }
    return [...found].sort((a, b) => a.localeCompare(b, 'es'))
  },
}

export type Conversacion = {
  id_conversacion: number
  titulo: string | null
  creado_en: string
  actualizado_en: string
}

export type Mensaje = {
  id_mensaje: number
  rol: 'USUARIO' | 'ASISTENTE'
  contenido: string
  creado_en: string
  metadatos: Record<string, unknown>
}

export type VentanaCupo = {
  usadas: number
  limite: number
  restantes: number
  reinicia_en_segundos: number
}

export type Cupo = {
  tipo: 'VISITANTE' | 'REGISTRADO'
  hora: VentanaCupo
  dia: VentanaCupo
  modo: 'modelo' | 'basico'
}

export type OrigenRespuesta = 'modelo' | 'reglas' | 'cache'

export type ViajeRelacionado = {
  id_viaje?: number
  origen?: string
  destino?: string
  fecha_salida?: string
  hora_salida?: string
  precio?: number | string
  sillas_disponibles?: number
}

export type EventoAsistente =
  | { tipo: 'inicio'; conversacion_id: number | null; origen?: OrigenRespuesta; modo_basico?: boolean }
  | { tipo: 'token'; texto: string }
  | { tipo: 'herramienta'; nombre: string; estado: string }
  | {
      tipo: 'fin'
      mensaje_id: number | null
      texto?: string
      origen?: OrigenRespuesta
      modelo?: string | null
      modo_basico?: boolean
      tokens_entrada?: number
      tokens_salida?: number
      viajes_relacionados?: ViajeRelacionado[]
      sugerencias_seguimiento?: string[]
      cupo?: Cupo
    }
  | { tipo: 'error'; codigo: string; mensaje: string }

export const asistenteApi = {
  cupo: (token?: Token) => apiRequest<Cupo>('/asistente/cupo', token),
  conversaciones: (token: Token) =>
    apiRequest<Conversacion[]>('/asistente/conversaciones', token),
  crearConversacion: (token: Token) =>
    apiRequest<Conversacion>('/asistente/conversaciones', token, 'POST'),
  mensajes: (id: number, token: Token) =>
    apiRequest<Mensaje[]>(`/asistente/conversaciones/${id}`, token),
  eliminarConversacion: (id: number, token: Token) =>
    apiRequest<void>('/asistente/conversaciones/' + id, token, 'DELETE'),

  /**
   * Envía un mensaje y entrega los eventos SSE al componente. Se usa fetch en lugar
   * de EventSource porque el token Clerk viaja en la cabecera Authorization.
   * Sin token la consulta es anónima: el backend no persiste historial y aplica
   * el límite de visitantes.
   */
  async enviar(
    mensaje: string,
    token: Token | undefined,
    conversacionId: number | null,
    onEvento: (evento: EventoAsistente) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    if (!apiBase) throw new Error('Configura la dirección del backend de ViajaYa.')
    let jwt: string | null = null
    if (token) {
      jwt = await token()
      if (!jwt) throw new Error('Inicia sesión para usar el asistente.')
    }
    const headers: Record<string, string> = { 'Content-Type': 'application/json' }
    if (jwt) headers.Authorization = 'Bearer ' + jwt
    let response: Response
    try {
      response = await fetch(apiBase + '/asistente/chat', {
        method: 'POST',
        headers,
        body: JSON.stringify({ mensaje, conversacion_id: conversacionId }),
        signal,
      })
    } catch (cause) {
      if (cause instanceof DOMException && cause.name === 'AbortError') throw cause
      throw new Error(NETWORK_ERROR)
    }
    if (!response.ok) {
      const cuerpo = await response.json().catch(() => ({}))
      const error =
        cuerpo?.detail && typeof cuerpo.detail === 'object' ? cuerpo.detail : cuerpo
      const detalle =
        (typeof error.detail === 'string' && error.detail) ||
        (typeof error.mensaje === 'string' && error.mensaje) ||
        (typeof cuerpo?.detail === 'string' && cuerpo.detail) ||
        ''
      const espera = Number(response.headers.get('Retry-After') || 0)
      const esperaTexto =
        response.status === 429 && espera > 0
          ? ' Intenta en ' + Math.max(1, Math.ceil(espera / 60)) + ' min.'
          : ''
      const mensaje =
        response.status === 401
          ? 'Inicia sesión para usar el asistente.'
          : response.status === 429
            ? detalle || 'Alcanzaste el límite de consultas del asistente.'
            : response.status === 503
              ? 'El asistente no está disponible en este momento. Intenta de nuevo en unos minutos.'
              : detalle || 'No se pudo iniciar la conversación.'
      throw new Error(mensaje + esperaTexto)
    }
    if (!response.body) throw new Error('El servidor no devolvió una transmisión.')

    const lector = response.body.getReader()
    const decodificar = new TextDecoder()
    let pendiente = ''
    let finalizado = false
    try {
      while (true) {
        const { done, value } = await lector.read()
        if (done) break
        pendiente += decodificar.decode(value, { stream: true })
        const bloques = pendiente.split('\n\n')
        pendiente = bloques.pop() ?? ''
        for (const bloque of bloques) {
          const nombre = /^event:\s*(.+)$/m.exec(bloque)?.[1]
          const datos = /^data:\s*(.+)$/m.exec(bloque)?.[1]
          if (nombre && datos) {
            let evento: EventoAsistente
            try {
              // El nombre del evento SSE viaja en la línea "event:"; el JSON de
              // "data:" no incluye "tipo". Se combina aquí para discriminar la unión.
              evento = { ...JSON.parse(datos), tipo: nombre } as EventoAsistente
            } catch {
              throw new Error('El servidor devolvió una respuesta inválida.')
            }
            onEvento(evento)
            if (evento.tipo === 'fin' || evento.tipo === 'error') {
              finalizado = true
              await lector.cancel()
              return
            }
          }
        }
      }
    } finally {
      lector.releaseLock()
    }
    if (!finalizado) {
      throw new Error('La conexión terminó antes de completar la respuesta del asistente.')
    }
  },
}
