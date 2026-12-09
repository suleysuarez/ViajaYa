// Modificado por: Suley.
import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Bot, Clock3, Maximize2, MessageCircle, Plus, RotateCcw,
  Send, Square, Trash2, BusFront, Info, Minimize2, Sparkles,
} from 'lucide-react'
import {
  asistenteApi,
  type Conversacion,
  type Cupo,
  type EventoAsistente,
  type Token,
  type ViajeRelacionado,
} from '../services/api'
import { quotaExhaustedText, quotaText } from '../utils/assistant'

type Item = {
  id: string
  rol: 'USUARIO' | 'ASISTENTE'
  contenido: string
  estado: 'pensando' | 'listo' | 'error'
  viajes?: ViajeRelacionado[]
  sugerencias?: string[]
}
const SUGERENCIAS = [
  'Viajes de mañana a Cúcuta',
  'Precio a Bucaramanga',
  'Sillas disponibles esta noche',
  'Qué día conviene viajar',
]

/** Aborta la consulta si el backend no cierra la transmisión. */
const ESPERA_MAXIMA_MS = 35_000
/** Aviso dentro del chat cuando la respuesta tarda más de lo normal. */
const AVISO_LENTO_MS = 8_000
const TEXTO_TIEMPO_AGOTADO =
  'El asistente tardó demasiado en responder. Revisa tu conexión e intenta de nuevo.'
const TEXTO_CANCELADO = 'Consulta cancelada.'

const precioViaje = (valor: number | string | undefined) => {
  const numero = Number(valor)
  return Number.isFinite(numero)
    ? '$' + numero.toLocaleString('es-CO', { maximumFractionDigits: 0 })
    : 'Precio no disponible'
}

const fechaCorta = (value: string) => {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Reciente'
  const hoy = new Date()
  const ayer = new Date(hoy)
  ayer.setDate(hoy.getDate() - 1)
  if (date.toDateString() === hoy.toDateString()) return 'Hoy'
  if (date.toDateString() === ayer.toDateString()) return 'Ayer'
  return date.toLocaleDateString('es-CO', { day: 'numeric', month: 'short' })
}

function TarjetaPersonalidad({ compact = false }: { compact?: boolean }) {
  return (
    <section
      className={'vy-assistant-personality' + (compact ? ' is-compact' : '')}
      aria-label="Asistente ViajaYa"
    >
      <span className="vy-assistant-avatar" aria-hidden="true">
        <Sparkles size={compact ? 19 : 23} />
        <i className="vy-assistant-status-dot" />
      </span>
      <div className="vy-assistant-personality-copy">
        <div className="vy-assistant-personality-head">
          <strong>Asistente ViajaYa</strong>
          <span className="vy-assistant-status" role="status">
            <i aria-hidden="true" />Disponible ahora
          </span>
        </div>
        <span className="vy-assistant-tagline">Tu compañero de viaje</span>
        <p>Estoy aquí para ayudarte a descubrir rutas, consultar viajes y encontrar tu próximo destino.</p>
      </div>
    </section>
  )
}

function detallesRespuesta(
  item: Item,
  enviar: (texto: string) => void,
  busy: boolean,
  agotado: boolean,
) {
  return (
    <>
      {item.viajes && item.viajes.length > 0 && (
        <div className="vy-assistant-trip-cards" aria-label="Viajes relacionados">
          {item.viajes.map((viaje, index) => (
            <article key={viaje.id_viaje ?? index} className="vy-assistant-trip-card">
              <strong>{viaje.origen} → {viaje.destino}</strong>
              <span>{precioViaje(viaje.precio)}</span>
              {(viaje.fecha_salida || viaje.hora_salida) && (
                <small>{[viaje.fecha_salida, viaje.hora_salida?.slice(0, 5)].filter(Boolean).join(' · ')}</small>
              )}
              {typeof viaje.sillas_disponibles === 'number' && (
                <small>{viaje.sillas_disponibles} sillas disponibles</small>
              )}
            </article>
          ))}
        </div>
      )}
      {item.sugerencias && item.sugerencias.length > 0 && (
        <div className="vy-assistant-followups">
          {item.sugerencias.map((suggestion) => (
            <button key={suggestion} type="button" onClick={() => enviar(suggestion)} disabled={busy || agotado}>
              {suggestion}
            </button>
          ))}
        </div>
      )}
    </>
  )
}

export function Assistant({ registered, token }: { token?: Token; registered: boolean }) {
  const [open, setOpen] = useState(false)
  const [expanded, setExpanded] = useState(false)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [mensajes, setMensajes] = useState<Item[]>([])
  const [conversaciones, setConversaciones] = useState<Conversacion[]>([])
  const [conversacionId, setConversacionId] = useState<number | null>(null)
  const [cupo, setCupo] = useState<Cupo | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [ultima, setUltima] = useState<string | null>(null)
  const [lento, setLento] = useState(false)
  const [modoBasico, setModoBasico] = useState(false)
  const field = useRef<HTMLInputElement>(null)
  const toggle = useRef<HTMLButtonElement>(null)
  const log = useRef<HTMLDivElement>(null)
  const abort = useRef<AbortController | null>(null)
  const enviando = useRef(false)
  const solicitud = useRef(0)
  const temporizador = useRef<number | null>(null)
  const avisoLento = useRef<number | null>(null)
  const puedeHistorial = registered && Boolean(token)
  const disponible = !registered || Boolean(token)
  const agotado = Boolean(cupo && (cupo.dia.restantes <= 0 || cupo.hora.restantes <= 0))
  const conversacionActiva = conversaciones.find((item) => item.id_conversacion === conversacionId)
  const titulo = conversacionActiva?.titulo || (mensajes[0]?.contenido.slice(0, 52) || 'Tu asistente de viajes')

  const recargar = useCallback(async () => {
    try {
      const [historial, cupoActual] = await Promise.all([
        puedeHistorial && token ? asistenteApi.conversaciones(token) : Promise.resolve<Conversacion[]>([]),
        asistenteApi.cupo(puedeHistorial ? token : undefined),
      ])
      setConversaciones(historial)
      setCupo(cupoActual)
    } catch (cause) {
      setError((cause as Error).message || 'No fue posible cargar el asistente. Inténtalo de nuevo.')
    }
  }, [token, puedeHistorial])

  const cargarCupo = useCallback(async () => {
    try {
      setCupo(await asistenteApi.cupo(puedeHistorial ? token : undefined))
    } catch {
      // El chat puede seguir funcionando aunque el contador no esté disponible.
    }
  }, [token, puedeHistorial])

  useEffect(() => {
    if (!puedeHistorial) {
      setConversaciones([])
      setConversacionId(null)
    }
  }, [puedeHistorial])

  useEffect(() => {
    if (open) void recargar()
  }, [open, recargar])
  useEffect(() => {
    if (open) field.current?.focus()
  }, [open, expanded])
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [mensajes])
  useEffect(() => {
    if (!open || !cupo || cupo.dia.restantes <= 0 || cupo.hora.restantes > 0) return
    const espera = Math.max(1, cupo.hora.reinicia_en_segundos)
    const timer = window.setTimeout(() => void recargar(), Math.min(espera, 60) * 1000)
    return () => window.clearTimeout(timer)
  }, [open, cupo, recargar])

  useEffect(() => () => {
    if (temporizador.current) window.clearTimeout(temporizador.current)
    if (avisoLento.current) window.clearTimeout(avisoLento.current)
    abort.current?.abort()
  }, [])

  const enviar = useCallback(async (texto: string) => {
    const pregunta = texto.trim()
    // ``enviando`` evita dos envíos seguidos antes de que React actualice ``busy``.
    if (!disponible || !pregunta || busy || agotado || enviando.current) return
    enviando.current = true
    const miSolicitud = ++solicitud.current
    abort.current?.abort()
    const control = new AbortController()
    abort.current = control
    const assistantId = 'a' + Date.now() + Math.random().toString(36).slice(2, 6)
    let tiempoAgotado = false
    setUltima(pregunta)
    setInput('')
    setError(null)
    setLento(false)
    setModoBasico(false)
    setBusy(true)

    if (temporizador.current) window.clearTimeout(temporizador.current)
    if (avisoLento.current) window.clearTimeout(avisoLento.current)
    temporizador.current = window.setTimeout(() => {
      tiempoAgotado = true
      control.abort()
    }, ESPERA_MAXIMA_MS)
    avisoLento.current = window.setTimeout(() => setLento(true), AVISO_LENTO_MS)

    setMensajes((items) => [
      ...items,
      { id: 'u' + assistantId, rol: 'USUARIO', contenido: pregunta, estado: 'listo' },
      { id: assistantId, rol: 'ASISTENTE', contenido: '', estado: 'pensando' },
    ])

    const marcarError = (mensaje: string) => {
      setError(mensaje)
      setMensajes((items) => items.map((item) => item.id === assistantId
        ? { ...item, contenido: item.contenido || mensaje, estado: 'error' }
        : item))
    }

    const manejar = (evento: EventoAsistente) => {
      if (evento.tipo === 'inicio') {
        setConversacionId(evento.conversacion_id)
        if (evento.modo_basico) setModoBasico(true)
      } else if (evento.tipo === 'token') {
        setMensajes((items) => items.map((item) => item.id === assistantId
          ? { ...item, contenido: item.contenido + evento.texto, estado: 'pensando' }
          : item))
      } else if (evento.tipo === 'fin') {
        if (evento.modo_basico || evento.origen === 'reglas') setModoBasico(true)
        if (evento.cupo) setCupo(evento.cupo)
        setMensajes((items) => items.map((item) => item.id === assistantId
          ? {
              ...item,
              contenido: item.contenido || evento.texto || 'No obtuve una respuesta.',
              estado: 'listo',
              viajes: evento.viajes_relacionados ?? [],
              sugerencias: evento.sugerencias_seguimiento ?? [],
            }
          : item))
      } else if (evento.tipo === 'error') {
        marcarError(evento.mensaje)
      }
    }

    try {
      await asistenteApi.enviar(
        pregunta,
        puedeHistorial ? token : undefined,
        puedeHistorial ? conversacionId : null,
        manejar,
        control.signal,
      )
    } catch (cause) {
      if (tiempoAgotado) {
        marcarError(TEXTO_TIEMPO_AGOTADO)
      } else if (control.signal.aborted) {
        // Detención manual: siempre se retira el indicador de «pensando».
        setMensajes((items) => items.map((item) => item.id === assistantId && item.estado === 'pensando'
          ? { ...item, contenido: item.contenido || TEXTO_CANCELADO, estado: 'listo' }
          : item))
      } else {
        void cargarCupo()
        marcarError((cause as Error).message || 'No se pudo completar la consulta.')
      }
    } finally {
      if (solicitud.current === miSolicitud) {
        if (temporizador.current) {
          window.clearTimeout(temporizador.current)
          temporizador.current = null
        }
        if (avisoLento.current) {
          window.clearTimeout(avisoLento.current)
          avisoLento.current = null
        }
        if (abort.current === control) abort.current = null
        enviando.current = false
        setLento(false)
        setBusy(false)
        void recargar()
      }
    }
  }, [token, disponible, puedeHistorial, conversacionId, recargar, cargarCupo, busy, agotado])

  const seleccionar = async (id: number) => {
    if (!token || !puedeHistorial || id === conversacionId || busy) return
    try {
      const items = await asistenteApi.mensajes(id, token)
      setConversacionId(id)
      setMensajes(items.map((item) => ({
        id: String(item.id_mensaje), rol: item.rol, contenido: item.contenido, estado: 'listo',
      })))
      setError(null)
    } catch (cause) {
      setError((cause as Error).message)
    }
  }

  const nueva = () => {
    if (busy) abort.current?.abort()
    if (temporizador.current) window.clearTimeout(temporizador.current)
    if (avisoLento.current) window.clearTimeout(avisoLento.current)
    temporizador.current = null
    avisoLento.current = null
    abort.current = null
    solicitud.current += 1
    enviando.current = false
    setConversacionId(null)
    setMensajes([])
    setError(null)
    setInput('')
    setLento(false)
    setModoBasico(false)
    setBusy(false)
  }

  const borrar = async (id: number) => {
    if (!token || !puedeHistorial || busy) return
    try {
      await asistenteApi.eliminarConversacion(id, token)
      if (id === conversacionId) nueva()
      await recargar()
    } catch (cause) {
      setError((cause as Error).message)
    }
  }

  const cerrar = () => {
    setExpanded(false)
    setOpen(false)
    toggle.current?.focus()
  }

  const composer = (
    <form className="vy-assistant-composer" onSubmit={(event) => {
      event.preventDefault()
      void enviar(input)
    }}>
      <input
        ref={field}
        aria-label="Consulta al asistente"
        placeholder={agotado ? 'Sin consultas disponibles' : 'Escribe tu pregunta sobre viajes…'}
        value={input}
        maxLength={500}
        disabled={!disponible || busy || agotado}
        onChange={(event) => setInput(event.target.value)}
      />
      <span className="vy-assistant-counter">{input.length} / 500</span>
      {busy ? (
        <button type="button" aria-label="Detener respuesta" onClick={() => abort.current?.abort()}>
          <Square size={16} />
        </button>
      ) : (
        <button type="submit" aria-label="Enviar consulta" disabled={!disponible || agotado || !input.trim()}>
          <Send size={17} />
        </button>
      )}
    </form>
  )

  const quota = cupo && (
    <div className="vy-assistant-quota" role="status">
      <span>{agotado ? quotaExhaustedText(cupo) : quotaText(cupo)}</span>
      <div
        className="vy-assistant-progress"
        role="progressbar"
        aria-label={quotaText(cupo)}
        aria-valuemin={0}
        aria-valuemax={cupo.hora.limite}
        aria-valuenow={Math.max(0, cupo.hora.limite - cupo.hora.restantes)}
      >
        <span style={{ width: (cupo.hora.limite ? ((cupo.hora.limite - cupo.hora.restantes) / cupo.hora.limite) * 100 : 0) + '%' }} />
      </div>
    </div>
  )

  const conversation = (
    <>
      {(cupo?.modo === 'basico' || modoBasico) && (
        <div className="vy-assistant-basic" role="note">
          <Info size={18} />
          <span>Estás usando el modo básico: respondo con información de rutas y precios, sin estimaciones. Vuelve más tarde para la versión completa.</span>
        </div>
      )}
      {!disponible && <p className="vy-assistant-inline-note">Inicia sesión para consultar el asistente.</p>}
      {mensajes.length === 0 ? (
        <div className="vy-assistant-empty">
          <TarjetaPersonalidad />
          <h2>¿A dónde quieres viajar?</h2>
          <p>Pregúntame por rutas, horarios, precios o sillas disponibles.</p>
          <div className="vy-assistant-suggestions">
            {SUGERENCIAS.map((suggestion, index) => {
              const icons = [Clock3, MessageCircle, BusFront, Info]
              const SuggestionIcon = icons[index]
              return (
                <button key={suggestion} type="button" onClick={() => void enviar(suggestion)} disabled={!disponible || busy || agotado}>
                  <span><SuggestionIcon size={18} /></span>{suggestion}
                </button>
              )
            })}
          </div>
        </div>
      ) : (
        <div className="vy-assistant-messages" ref={log} role="log" aria-busy={busy}>
          {mensajes.map((item) => (
            <article key={item.id} className={'vy-assistant-message ' + (item.rol === 'USUARIO' ? 'is-user' : 'is-assistant') + (item.estado === 'error' ? ' is-error' : '')}>
              {item.rol === 'ASISTENTE' && <span className="vy-assistant-message-icon" aria-hidden="true"><Sparkles size={16} /></span>}
              <div className="vy-assistant-message-body">
                <p>{item.contenido || (item.estado === 'pensando' ? 'Estoy consultando los viajes…' : '')}</p>
                {item.estado === 'pensando' && !item.contenido && <span className="vy-assistant-loading-dots" aria-label="Consultando"><i /><i /><i /></span>}
                {item.estado === 'pensando' && item.contenido && <span className="vy-assistant-streaming">Generando respuesta…</span>}
                {item.estado === 'pensando' && lento && (
                  <span className="vy-assistant-streaming" role="status">Esto está tardando más de lo normal…</span>
                )}
                {detallesRespuesta(item, enviar, busy, agotado)}
              </div>
            </article>
          ))}
        </div>
      )}
      {error && (
        <div className="vy-assistant-error" role="alert">
          <span>{error}</span>
          {ultima && <button type="button" onClick={() => void enviar(ultima)} disabled={busy || agotado}><RotateCcw size={14} /> Reintentar</button>}
        </div>
      )}
      <div className="vy-assistant-composer-wrap">
        {composer}
        <p>El asistente solo responde sobre viajes y no puede comprar ni cancelar. No compartas datos personales.</p>
      </div>
    </>
  )

  return (
    <aside className={'assistant vy-assistant' + (expanded ? ' assistant--expanded' : '')}>
      {open && !expanded && (
        <section className="chat card vy-assistant-compact" aria-label="Asistente de viajes" onKeyDown={(event) => {
          if (event.key === 'Escape') cerrar()
        }}>
          <header className="vy-assistant-compact-header">
            <div className="vy-assistant-heading">
              <span className="vy-assistant-brand"><Sparkles size={19} /></span>
              <div><h3>Asistente de viajes</h3><p>{puedeHistorial ? 'Historial guardado' : 'Modo visitante · sin historial'}</p></div>
            </div>
            <div className="vy-assistant-window-actions">
              <button type="button" aria-label="Expandir asistente" onClick={() => setExpanded(true)}><Maximize2 size={16} /></button>
              <button type="button" aria-label="Minimizar asistente" onClick={cerrar}><Minimize2 size={17} /></button>
            </div>
          </header>
          {quota}
          {(cupo?.modo === 'basico' || modoBasico) && (
            <div className="vy-assistant-basic" role="note">
              <Info size={18} />
              <span>Estás usando el modo básico: respondo con información de rutas y precios, sin estimaciones. Vuelve más tarde para la versión completa.</span>
            </div>
          )}
          {!registered && <a className="vy-assistant-visitor-cta" href="#registro">Crea tu cuenta para tener más consultas y guardar tu historial.</a>}
          {puedeHistorial && (
            <div className="vy-assistant-conversation-strip">
              <span>{titulo}</span>
              <button type="button" onClick={() => setExpanded(true)}>Historial</button>
            </div>
          )}
          <div className="vy-assistant-compact-body">
            {mensajes.length === 0 ? (
              <div className="vy-assistant-compact-empty">
                <TarjetaPersonalidad compact />
                <p>Consulta rutas, horarios, precios y disponibilidad de sillas.</p>
                <div className="vy-assistant-compact-suggestions">
                  {SUGERENCIAS.slice(0, 2).map((suggestion) => <button key={suggestion} type="button" onClick={() => void enviar(suggestion)}>{suggestion}</button>)}
                </div>
              </div>
            ) : (
              <div className="vy-assistant-messages" ref={log} role="log" aria-busy={busy}>
                {mensajes.slice(-4).map((item) => (
                  <article key={item.id} className={'vy-assistant-message ' + (item.rol === 'USUARIO' ? 'is-user' : 'is-assistant')}>
                    {item.rol === 'ASISTENTE' && <span className="vy-assistant-message-icon" aria-hidden="true"><Sparkles size={16} /></span>}
                    <div className="vy-assistant-message-body">
                      <p>{item.contenido || 'Estoy consultando los viajes…'}</p>
                      {item.estado === 'pensando' && !item.contenido && <span className="vy-assistant-loading-dots" aria-label="Consultando"><i /><i /><i /></span>}
                      {item.estado === 'pensando' && lento && (
                        <span className="vy-assistant-streaming" role="status">Esto está tardando más de lo normal…</span>
                      )}
                      {detallesRespuesta(item, enviar, busy, agotado)}
                    </div>
                  </article>
                ))}
              </div>
            )}
          </div>
          {error && (
            <div className="vy-assistant-error" role="alert">
              <span>{error}</span>
              {ultima && <button type="button" onClick={() => void enviar(ultima)} disabled={busy || agotado}><RotateCcw size={14} /> Reintentar</button>}
            </div>
          )}
          <div className="vy-assistant-compact-composer">{composer}<p>{registered ? 'Consultas sobre viajes · Tu historial se conserva 30 días' : 'Consultas sobre viajes · Sin historial en modo visitante'}</p></div>
        </section>
      )}
      {expanded && (
        <section className="vy-assistant-fullscreen" aria-label="Asistente de viajes" onKeyDown={(event) => {
          if (event.key === 'Escape') setExpanded(false)
        }}>
          <aside className="vy-assistant-sidebar">
            {puedeHistorial ? (
              <>
                <button type="button" className="vy-assistant-new" onClick={nueva}><Plus size={17} /> Nueva conversación</button>
                <h2>Historial reciente</h2>
              <div className="vy-assistant-history">
                {conversaciones.map((item) => (
                  <div key={item.id_conversacion} className={'vy-assistant-history-item' + (item.id_conversacion === conversacionId ? ' is-active' : '')}>
                    <button type="button" onClick={() => void seleccionar(item.id_conversacion)}>
                      <strong>{item.titulo || 'Conversación sin título'}</strong>
                      <span>{fechaCorta(item.actualizado_en)}</span>
                    </button>
                    <button type="button" aria-label={'Eliminar ' + (item.titulo || 'conversación')} onClick={() => void borrar(item.id_conversacion)} disabled={busy}><Trash2 size={14} /></button>
                  </div>
                ))}
                {conversaciones.length === 0 && <p className="vy-assistant-history-empty">Tus conversaciones recientes aparecerán aquí.</p>}
              </div>
                <div className="vy-assistant-sidebar-footer">Las conversaciones se conservan 30 días.</div>
              </>
            ) : registered ? (
              <div className="vy-assistant-visitor-panel">
                <span className="vy-assistant-brand"><Sparkles size={19} /></span>
                <h2>Verificando tu sesión</h2>
                <p>Estamos preparando tu asistente. Si el mensaje continúa, vuelve a cargar la página.</p>
              </div>
            ) : (
              <div className="vy-assistant-visitor-panel">
                <span className="vy-assistant-brand"><Sparkles size={19} /></span>
                <h2>Tu historial te espera</h2>
                <p>Inicia sesión o regístrate para guardar tus conversaciones y consultarlas cuando quieras.</p>
                <a href="#registro">Crear cuenta</a>
              </div>
            )}
          </aside>
          <div className="vy-assistant-workspace">
            <header className="vy-assistant-full-header">
              <div className="vy-assistant-full-brand">
                <span className="vy-assistant-full-brand-icon" aria-hidden="true"><Bot size={20} /></span>
                <div className="vy-assistant-full-brand-copy">
                  <div className="vy-assistant-full-title-row">
                    <h1>Tu asistente de viajes</h1>
                    <span className="vy-assistant-online-dot" aria-label="En línea" title="En línea" />
                  </div>
                  <p>Rutas, horarios, sillas y estimaciones ViajaYa</p>
                </div>
              </div>
              {quota && <div className="vy-assistant-full-quota">{quota}</div>}
              <button
                type="button"
                className="vy-assistant-minimize"
                aria-label="Minimizar asistente"
                title="Minimizar asistente"
                onClick={() => {
                  setExpanded(false)
                  setOpen(true)
                }}
              >
                <Minimize2 size={16} />
                <span>Minimizar</span>
              </button>
            </header>
            <main className="vy-assistant-conversation">{conversation}</main>
          </div>
        </section>
      )}
      <button type="button" className="chat-toggle vy-assistant-ai-button" ref={toggle} aria-expanded={open} aria-label="Asistente" onClick={() => {
        if (expanded) { setExpanded(false); setOpen(true) } else setOpen((value) => !value)
      }}>
        <Sparkles size={19} aria-hidden="true" /> <span>Asistente</span>
      </button>
    </aside>
  )
}
