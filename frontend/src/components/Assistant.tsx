import { useCallback, useEffect, useRef, useState } from 'react'
import { MessageCircle, Plus, RotateCcw, Send, Square, Trash2, X } from 'lucide-react'
import {
  asistenteApi,
  type Conversacion,
  type Cupo,
  type EventoAsistente,
  type Token,
} from '../services/api'
import {
  exhaustedWindow,
  quotaExhaustedText,
  quotaText,
} from '../utils/assistant'

type Item = {
  id: string
  rol: 'USUARIO' | 'ASISTENTE'
  contenido: string
  estado: 'pensando' | 'listo' | 'error'
}

type Estado = 'desconectado' | 'conectando' | 'conectado' | 'error'

const SUGERENCIAS = [
  '¿Qué viajes tengo próximamente?',
  'Busca salidas de Pamplona a Cúcuta',
  '¿Cuál es la política de cancelación?',
  '¿Qué métodos de pago acepta ViajaYa?',
]

export function Assistant({
  demo,
  registered,
  token,
}: {
  demo: boolean
  token?: Token
  registered: boolean
}) {
  const [open, setOpen] = useState(false)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [mensajes, setMensajes] = useState<Item[]>([])
  const [conversaciones, setConversaciones] = useState<Conversacion[]>([])
  const [conversacionId, setConversacionId] = useState<number | null>(null)
  const [cupo, setCupo] = useState<Cupo | null>(null)
  const [estado, setEstado] = useState<Estado>('desconectado')
  const [error, setError] = useState<string | null>(null)
  const [ultima, setUltima] = useState<string | null>(null)
  const [cupo, setCupo] = useState<Cupo | null>(null)
  const field = useRef<HTMLInputElement>(null)
  const toggle = useRef<HTMLButtonElement>(null)
  const log = useRef<HTMLDivElement>(null)
  const abort = useRef<AbortController | null>(null)
  const puedeHistorial = registered && !demo && Boolean(token)
  const disponible = !demo && (!registered || Boolean(token))
  const agotado = cupo ? (cupo.dia.restantes === 0 || cupo.hora.restantes === 0) : false
const sinCupo = Boolean(
    cupo && (cupo.dia.restantes === 0 || cupo.hora.restantes === 0),
  )

  const recargar = useCallback(async () => {
    if (demo) return
    setEstado('conectando')
    try {
      const [historial, cupoActual] = await Promise.all([
        puedeHistorial && token
          ? asistenteApi.conversaciones(token)
          : Promise.resolve<Conversacion[]>([]),
        asistenteApi.cupo(puedeHistorial ? token : undefined),
      ])
      setConversaciones(historial)
      setCupo(cupoActual)
      setEstado('conectado')
    } catch {
      setEstado('error')
    }
  }, [token, puedeHistorial, demo])

  const cargarCupo = useCallback(async () => {
    if (!token || !registered || demo) return
    try {
      setCupo(await asistenteApi.cupo(token))
    } catch {
      /* si falla, el chat sigue funcionando sin mostrar el cupo */
    }
  }, [token, registered, demo])

  useEffect(() => {
    if (open) void recargar()
  }, [open, recargar])

  useEffect(() => {
    if (open) void cargarCupo()
  }, [open, cargarCupo])

  useEffect(() => {
    if (open) field.current?.focus()
  }, [open])

  // Si se agotó el cupo por hora, actualiza el contador cuando se reinicie.
  useEffect(() => {
    if (!open || !cupo || cupo.dia.restantes === 0 || cupo.hora.restantes > 0) return
    const espera = Math.max(1, cupo.hora.reinicia_en_segundos)
    const temporizador = window.setTimeout(
      () => void recargar(),
      Math.min(espera, 60) * 1000,
    )
    return () => window.clearTimeout(temporizador)
  }, [open, cupo, recargar])

  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [mensajes])

  const enviar = useCallback(
    async (texto: string) => {
      if (!disponible || !texto.trim()) return
      abort.current?.abort()
      const control = new AbortController()
      abort.current = control
      const asistenteId = 'a' + Date.now()
      setUltima(texto)
      setInput('')
      setError(null)
      setBusy(true)
      setMensajes((actuales) => [
        ...actuales,
        { id: 'u' + asistenteId, rol: 'USUARIO', contenido: texto, estado: 'listo' },
        { id: asistenteId, rol: 'ASISTENTE', contenido: '', estado: 'pensando' },
      ])

      const manejar = (evento: EventoAsistente) => {
        if (evento.tipo === 'inicio') {
          setConversacionId(evento.conversacion_id)
        } else if (evento.tipo === 'token') {
          setMensajes((actuales) =>
            actuales.map((m) =>
              m.id === asistenteId
                ? { ...m, contenido: m.contenido + evento.texto, estado: 'pensando' }
                : m,
            ),
          )
        } else if (evento.tipo === 'fin') {
          setMensajes((actuales) =>
            actuales.map((m) =>
              m.id === asistenteId
                ? {
                    ...m,
                    contenido: m.contenido || evento.texto || 'No obtuve una respuesta.',
                    estado: 'listo',
                  }
                : m,
            ),
          )
        } else if (evento.tipo === 'error') {
          setError(evento.mensaje)
          setMensajes((actuales) =>
            actuales.map((m) =>
              m.id === asistenteId ? { ...m, estado: 'error' } : m,
            ),
          )
        }
      }

      try {
        await asistenteApi.enviar(
          texto,
          puedeHistorial ? token : undefined,
          puedeHistorial ? conversacionId : null,
          manejar,
          control.signal,
        )
      } catch (e) {
        if (!control.signal.aborted) {
          void cargarCupo()
          const mensaje = (e as Error).message
          setError(mensaje)
          setMensajes((actuales) =>
            actuales.map((m) =>
              m.id === asistenteId
                ? { ...m, contenido: m.contenido || mensaje, estado: 'error' }
                : m,
            ),
          )
        }
      } finally {
        if (abort.current === control) abort.current = null
        setBusy(false)
        void recargar()
      }
    },
    [token, disponible, puedeHistorial, conversacionId, recargar],
  )

  const seleccionar = async (id: number) => {
    if (!token || !puedeHistorial || id === conversacionId || busy) return
    try {
      const items = await asistenteApi.mensajes(id, token)
      setConversacionId(id)
      setMensajes(
        items.map((m) => ({
          id: String(m.id_mensaje),
          rol: m.rol,
          contenido: m.contenido,
          estado: 'listo' as const,
        })),
      )
      setError(null)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  /** La conversación se crea en el servidor con el primer mensaje, no antes. */
  const nueva = () => {
    if (busy) abort.current?.abort()
    setConversacionId(null)
    setMensajes([])
    setError(null)
    if (!token || !puedeHistorial) return
    try {
      const creada = await asistenteApi.crearConversacion(token)
      setConversacionId(creada.id_conversacion)
      await recargar()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const borrar = async (id: number) => {
    if (!token || !puedeHistorial || busy) return
    try {
      await asistenteApi.eliminarConversacion(id, token)
      if (id === conversacionId) {
        setConversacionId(null)
        setMensajes([])
      }
      await recargar()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const cerrar = () => {
    setOpen(false)
    toggle.current?.focus()
  }

  return (
    <aside className="assistant">
      {open && (
        <section
          className="chat card"
          aria-label="Asistente de viajes"
          onKeyDown={(e) => {
            if (e.key === 'Escape') cerrar()
          }}
        >
          <header>
            <h3>Asistente de viajes</h3>
            <button className="icon" aria-label="Cerrar asistente" onClick={cerrar}>
              <X />
            </button>
          </header>

          <div className="chat-estado" role="status">
            <span className={'punto ' + estado} />
            {!disponible
              ? demo
                ? 'Modo demo: inicia sesión real para consultar'
                : 'Inicia sesión para consultar'
              : estado === 'conectando' || estado === 'desconectado'
                ? 'Conectando…'
                : estado === 'error'
                  ? 'Sin conexión con el asistente'
                  : puedeHistorial
                    ? 'Conectado · historial guardado'
                    : 'Conectado · modo visitante'}
          </div>

          <p className="chat-aviso chat-aviso--info">
            El asistente solo responde sobre viajes, rutas y políticas de ViajaYa. Las
            predicciones son estimaciones basadas en datos históricos. Desde el chat no se
            puede comprar ni cancelar: hazlo en «Mis viajes».
          </p>

          {disponible && cupo && (
            <p className={'chat-cupo' + (agotado ? ' chat-cupo--agotado' : '')} role="status">
              {agotado ? quotaExhaustedText(cupo) : quotaText(cupo)}
            </p>
          )}

          {demo && (
            <p className="chat-aviso">
              Modo demo: el asistente inteligente requiere una sesión real de ViajaYa.
            </p>
          )}
          {!demo && !registered && (
            <p className="chat-aviso">
              Modo visitante: no guardamos tu historial. Inicia sesión para conservarlo
              y obtener más consultas diarias.
            </p>
          )}

          {disponible && cupo && (
            <p
              className={'chat-cupo' + (cupo.dia.restantes === 0 ? ' agotado' : '')}
              role="status"
            >
              {cupo.dia.restantes > 0
                ? `Te quedan ${cupo.dia.restantes} de ${cupo.dia.limite} consultas hoy.`
                : 'Alcanzaste tu límite diario de consultas. Se reinicia mañana a las 00:00 (hora Colombia).'}
              {cupo.dia.restantes > 0 && cupo.hora.restantes === 0
                ? ` Podrás volver a consultar en ${Math.max(
                    1,
                    Math.ceil(cupo.hora.reinicia_en_segundos / 60),
                  )} min.`
                : ''}
            </p>
          )}

          {puedeHistorial && (
            <div className="chat-historial">
              <label htmlFor="chat-conversacion">Historial</label>
              <select
                id="chat-conversacion"
                value={conversacionId ?? ''}
                onChange={(e) => void seleccionar(Number(e.target.value))}
                disabled={busy}
              >
                <option value="">Nueva conversación</option>
                {conversaciones.map((c) => (
                  <option key={c.id_conversacion} value={c.id_conversacion}>
                    {(c.titulo || 'Conversación').slice(0, 48)}
                  </option>
                ))}
              </select>
              <button
                className="icon"
                aria-label="Nueva conversación"
                title="Nueva conversación"
                onClick={() => void nueva()}
                disabled={busy}
              >
                <Plus size={16} />
              </button>
              {conversacionId !== null && (
                <button
                  className="icon"
                  aria-label="Eliminar conversación"
                  title="Eliminar conversación"
                  onClick={() => void borrar(conversacionId)}
                  disabled={busy}
                >
                  <Trash2 size={16} />
                </button>
              )}
            </div>
          )}

          {disponible && mensajes.length === 0 && (
            <div className="chat-sugerencias">
              <p>¿En qué puedo ayudarte hoy?</p>
              {SUGERENCIAS.map((s) => (
                <button key={s} onClick={() => void enviar(s)} disabled={busy || agotado}>
                  {s}
                </button>
              ))}
            </div>
          )}

          <div className="chat-log" ref={log} role="log" aria-busy={busy}>
            {mensajes.map((m) => (
              <div key={m.id} className={'chat-mensaje ' + m.rol + ' ' + m.estado}>
                <p>
                  <b>{m.rol === 'USUARIO' ? 'Tú' : 'ViajaYa'}</b>
                  {m.rol === 'ASISTENTE' && m.estado === 'pensando' && !m.contenido
                    ? ' · pensando…'
                    : ' · ' + m.contenido}
                </p>
              </div>
            ))}
          </div>

          {error && (
            <div className="chat-error" role="alert">
              <span>{error}</span>
              {ultima && (
                <button onClick={() => void enviar(ultima)} disabled={busy || agotado}>
                  <RotateCcw size={14} /> Reintentar
                </button>
              )}
            </div>
          )}

          <form
            onSubmit={(e) => {
              e.preventDefault()
              void enviar(input)
            }}
          >
            <input
              ref={field}
              aria-label="Consulta al asistente"
              placeholder={
                !disponible
                  ? 'Inicia sesión para consultar'
                  : sinCupo
                    ? 'Sin consultas disponibles'
                    : 'Pregunta sobre tus viajes, rutas o políticas…'
              }
              required
              disabled={!disponible || busy || agotado}
              value={input}
              maxLength={1000}
              onChange={(e) => setInput(e.target.value)}
            />
            {busy ? (
              <button type="button" aria-label="Detener respuesta" onClick={() => abort.current?.abort()}>
                <Square size={16} />
              </button>
            ) : (
              <button aria-label="Enviar consulta" disabled={!disponible || agotado}>
                <Send size={16} />
              </button>
            )}
          </form>
        </section>
      )}
      <button
        className="chat-toggle"
        ref={toggle}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <MessageCircle size={18} /> Asistente
      </button>
    </aside>
  )
}
