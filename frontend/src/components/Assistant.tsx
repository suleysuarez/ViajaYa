import { useEffect, useRef, useState } from 'react'
import { MessageCircle, Send, X } from 'lucide-react'
import { travelApi, type Token, type Cupo } from '../services/api'
import type { Trip, Purchase } from '../types/travel'
import { clock, dateLabel, money } from '../utils/format'
import { seatsFor } from '../data/demo'
export function Assistant({
  demo,
  registered, token,
  trips,
  orders,
}: {
  demo: boolean
  token?: Token
  registered: boolean
  trips: Trip[]
  orders: Purchase[]
}) {
  const [open, setOpen] = useState(false),
    [input, setInput] = useState(''),
    [busy, setBusy] = useState(false)
  const [messages, setMessages] = useState<{ q: string; a: string }[]>([])
  const field = useRef<HTMLInputElement>(null),
    toggle = useRef<HTMLButtonElement>(null),
    log = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (open) field.current?.focus()
  }, [open])
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [messages])
  const [quota,setQuota]=useState<Cupo|null>(null)
  useEffect(()=>{let active=true
    if(open&&!demo)travelApi.cupo(token).then(q=>{if(active)setQuota(q)}).catch(()=>{})
    return ()=>{active=false}
  },[open,demo,token])
  async function ask() {
    const q = input.trim()
    if (!q) return
    setBusy(true)
    setInput('')
    let a = ''
    try {
      if (!demo) {const reply=await travelApi.assistant(q,token);a=reply.mensaje;setQuota(reply)}
      else {
        const normalize = (s: string) =>
          s
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .toLowerCase()
        const question = normalize(q)
        const cities = [
          ...new Set(trips.flatMap((t) => [t.origin, t.destination])),
        ]
          .filter((c) => question.includes(normalize(c)))
          .sort(
            (a, b) =>
              question.indexOf(normalize(a)) - question.indexOf(normalize(b)),
          )
        if (/comprar|cancelar|reservar/.test(question))
          a = 'Para comprar o cancelar usa el buscador o Mis viajes.'
        else if (/mis viajes|mis tiquetes|mis reservas/.test(question)) {
          const active = orders.filter(
            (o) =>
              o.trip.departure > Date.now() &&
              (o.state === 'Pagada' || o.state === 'Pendiente') &&
              o.passengers.length > o.cancelled.length,
          )
          a = registered
            ? active.length
              ? active
                  .map(
                    (o) =>
                      o.trip.origin +
                      ' → ' +
                      o.trip.destination +
                      ' · ' +
                      dateLabel(o.trip.departure) +
                      ' · ' +
                      o.state,
                  )
                  .join('. ')
              : 'No tienes próximos viajes en esta sesión.'
            : 'Inicia sesión para consultar tus viajes.'
        } else if (!cities.length)
          a = 'Indica el origen y el destino. Por ejemplo: Pamplona a Cúcuta.'
        else {
          const hit = trips
            .filter(
              (t) =>
                !t.cancelled &&
                t.departure > Date.now() &&
                (cities.length > 1
                  ? t.origin === cities[0] && t.destination === cities[1]
                  : t.destination === cities[0]),
            )
            .sort((a, b) => a.departure - b.departure)[0]
          a = hit
            ? hit.origin +
              ' → ' +
              hit.destination +
              ', ' +
              dateLabel(hit.departure) +
              ' a las ' +
              clock(hit.departure) +
              '. Desde ' +
              money(hit.price) +
              '. Sillas libres: ' +
              seatsFor(hit, orders).filter((s) => s.state === 'Libre').length +
              '.'
            : 'Sin salidas de demostración para esa ruta.'
        }
      }
    } catch (e) {
      a = (e as Error).message
    } finally {
      setMessages((m) => [...m, { q, a }])
      setBusy(false)
    }
  }
  const close = () => {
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
            if (e.key === 'Escape') close()
          }}
        >
          <header>
            <h3>Asistente de viajes</h3>
            <button
              className="icon"
              aria-label="Cerrar asistente"
              onClick={close}
            >
              <X />
            </button>
          </header>
          <p>
            {demo
              ? 'Consulta de horarios y precios de ejemplo.'
              : 'Consulta rutas, precios y disponibilidad.'}
          </p>
          {quota&&<p>Cupo por hora: {quota.restantes} de {quota.limite} consultas disponibles.</p>}
          <div className="chat-log" ref={log} role="log">
            {messages.map(({ q, a }, i) => (
              <div key={i}>
                <p>
                  <b>Tú</b> · {q}
                </p>
                <p>
                  <b>ViajaYa</b> · {a}
                </p>
              </div>
            ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault()
              void ask()
            }}
          >
            <input
              ref={field}
              aria-label="Consulta al asistente"
              placeholder="¿A dónde viajas?"
              required
              value={input}
              maxLength={350}
              onChange={(e) => setInput(e.target.value)}
            />
            <button disabled={busy} aria-label="Enviar consulta">
              <Send size={16} />
            </button>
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
