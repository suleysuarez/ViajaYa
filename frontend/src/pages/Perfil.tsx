/* =============================================================================
   PERFIL DEL CLIENTE
   -----------------------------------------------------------------------------
   Datos personales (teléfono y documento con validación por campo), saldo de
   puntos, próximos viajes, reservas pendientes de pago e historial reciente.
   Todo viene del backend: GET /acceso/me y GET /venta/mis-compras.
   Estilos: ./Perfil.css (prefijo .pf-) y las etiquetas .mc-badge de MisCompras.
   ============================================================================= */

import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { CheckCircle, CircleAlert, RotateCcw, Save, Search } from 'lucide-react'

import { ApiError, apiRequest, type Token } from '../services/api'
import { apiErrorMessage } from '../utils/errors'
import { clock, colombiaTime, dateLabel, go, money } from '../utils/format'
import { effectiveOrderState, stateTone } from '../utils/orders'
import {
  DOCUMENT_TYPES,
  historyOrders,
  pendingOrders,
  pointsNote,
  profilePayload,
  safePoints,
  seatSummary,
  upcomingTickets,
  validateProfile,
  type FieldErrors,
  type ProfileOrder,
  type ProfileValues,
} from '../utils/profile'

import './MisCompras.css'
import './Perfil.css'

type User = {
  nombre: string
  apellido: string
  correo: string
  telefono: string | null
  tipo_documento: string | null
  num_documento: string | null
  puntos_acumulados: number
}

const HISTORY_LIMIT = 10

const toValues = (u: User): ProfileValues => ({
  telefono: u.telefono ?? '',
  tipo_documento: u.tipo_documento ?? '',
  num_documento: u.num_documento ?? '',
})

const badge = (state: string) =>
  stateTone(state) === 'neutral'
    ? 'mc-badge'
    : 'mc-badge mc-badge--' + stateTone(state)

function loadError(e: unknown) {
  return apiErrorMessage(
    e,
    'No se pudieron cargar tus datos. Revisa tu conexión e intenta de nuevo.',
  )

}

export function Perfil({ token }: { token: Token }) {
  const [user, setUser] = useState<User | null>(null)
  const [orders, setOrders] = useState<ProfileOrder[]>([])
  const [now, setNow] = useState(Date.now)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [values, setValues] = useState<ProfileValues>({
    telefono: '',
    tipo_documento: '',
    num_documento: '',
  })
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [saved, setSaved] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const [me, list] = await Promise.all([
        apiRequest<User>('/acceso/me', token),
        apiRequest<ProfileOrder[]>('/venta/mis-compras?size=50&page=1', token),
      ])

      setUser(me)
      setValues(toValues(me))
      setOrders(list)
      setNow(Date.now())
    } catch (e) {
      setError(loadError(e))
    } finally {
      setLoading(false)
    }
  }, [token])

  useEffect(() => {
    void load()
  }, [load])

  function change(field: keyof ProfileValues, value: string) {
    setValues((old) => ({ ...old, [field]: value }))
    setFieldErrors((old) => ({ ...old, [field]: '' }))
    setSaved(false)
  }

  async function save(e: FormEvent) {
    e.preventDefault()
    setFormError('')
    setSaved(false)

    const errors = validateProfile(values)
    setFieldErrors(errors)

    if (Object.keys(errors).length) return

    setSaving(true)

    try {
      const updated = await apiRequest<User>(
        '/acceso/me',
        token,
        'PATCH',
        profilePayload(values),
      )

      setUser(updated)
      setValues(toValues(updated))
      setSaved(true)
    } catch (err) {
      if (err instanceof ApiError && Object.keys(err.fieldErrors).length) {
        setFieldErrors(err.fieldErrors)
      } else if (err instanceof ApiError && err.status === 409) {
        setFieldErrors({
          num_documento: 'Ese documento ya está registrado en otra cuenta.',
        })
      } else {
          setFormError(
          apiErrorMessage(
            err,
            'No se pudo guardar. Revisa tu conexión e intenta de nuevo.',
          ),
        )
      }
    } finally {
      setSaving(false)
    }
  }

  if (loading && !user) {
    return (
      <main className="mc pf">
        <div className="mc__inner">
          <section className="glass mc__panel">
            <p className="mc__loading" role="status">
              Cargando tu perfil…
            </p>
          </section>
        </div>
      </main>
    )
  }

  if (error && !user) {
    return (
      <main className="mc pf">
        <div className="mc__inner">
          <section className="glass mc__panel">
            <div className="mc__notice" role="alert">
              <CircleAlert size={18} />
              <span>{error}</span>
              <button
                type="button"
                className="mc-btn mc-btn--ghost mc__notice-action"
                onClick={() => void load()}
              >
                <RotateCcw size={16} />
                Reintentar
              </button>
            </div>
          </section>
        </div>
      </main>
    )
  }

  if (!user) return null

  const upcoming = upcomingTickets(orders, now)
  const pending = pendingOrders(orders, now)
  const history = historyOrders(orders, now).slice(0, HISTORY_LIMIT)
  const pointsRows = history.filter((o) => pointsNote(o))

  return (
    <main className="mc pf">
      <div className="mc__inner">
        <section className="glass mc__panel" aria-labelledby="pf-titulo">
          <div className="mc__head">
            <div>
              <div className="mc__kicker">
                <i />
                Tu cuenta
              </div>

              <h1 className="mc__title" id="pf-titulo">
                Mi perfil
              </h1>
            </div>

            <div className="mc__actions">
              <button type="button" className="mc-btn" onClick={() => go('inicio')}>
                <Search size={18} />
                Buscar otro viaje
              </button>

              <button type="button" className="mc-btn mc-btn--ghost" onClick={() => go('cuenta')}>
                Ir a Mis viajes
              </button>
            </div>
          </div>

          <div className="pf__grid">
            <article className="mc-order mc-order--ok" aria-labelledby="pf-datos">
              <div>
                <h2 className="pf__h" id="pf-datos">
                  Mis datos
                </h2>
                <p className="mc-order__meta">
                  {user.nombre} {user.apellido} · {user.correo}
                </p>
              </div>

              <form className="pf-form" onSubmit={save} noValidate>
                <div className="pf-field">
                  <label htmlFor="pf-telefono">Teléfono</label>
                  <input
                    id="pf-telefono"
                    name="telefono"
                    inputMode="tel"
                    autoComplete="tel"
                    value={values.telefono}
                    maxLength={20}
                    aria-invalid={Boolean(fieldErrors.telefono)}
                    aria-describedby={fieldErrors.telefono ? 'pf-telefono-error' : undefined}
                    onChange={(e) => change('telefono', e.target.value)}
                  />
                  {fieldErrors.telefono && (
                    <span id="pf-telefono-error" className="pf-field__error" role="alert">
                      {fieldErrors.telefono}
                    </span>
                  )}
                </div>

                <div className="pf-field">
                  <label htmlFor="pf-tipo">Tipo de documento</label>
                  <select
                    id="pf-tipo"
                    name="tipo_documento"
                    value={values.tipo_documento}
                    aria-invalid={Boolean(fieldErrors.tipo_documento)}
                    aria-describedby={fieldErrors.tipo_documento ? 'pf-tipo-error' : undefined}
                    onChange={(e) => change('tipo_documento', e.target.value)}
                  >
                    <option value="">Sin especificar</option>
                    {DOCUMENT_TYPES.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                  {fieldErrors.tipo_documento && (
                    <span id="pf-tipo-error" className="pf-field__error" role="alert">
                      {fieldErrors.tipo_documento}
                    </span>
                  )}
                </div>

                <div className="pf-field">
                  <label htmlFor="pf-documento">Número de documento</label>
                  <input
                    id="pf-documento"
                    name="num_documento"
                    inputMode="numeric"
                    value={values.num_documento}
                    maxLength={15}
                    aria-invalid={Boolean(fieldErrors.num_documento)}
                    aria-describedby={fieldErrors.num_documento ? 'pf-documento-error' : undefined}
                    onChange={(e) => change('num_documento', e.target.value)}
                  />
                  {fieldErrors.num_documento && (
                    <span id="pf-documento-error" className="pf-field__error" role="alert">
                      {fieldErrors.num_documento}
                    </span>
                  )}
                </div>

                {formError && (
                  <div className="mc__notice" role="alert">
                    <CircleAlert size={18} />
                    <span>{formError}</span>
                  </div>
                )}

                {saved && (
                  <div className="mc__notice mc__notice--ok" role="status">
                    <CheckCircle size={18} />
                    <span>Tus datos se guardaron.</span>
                  </div>
                )}

                <div className="mc-pay__row">
                  <button type="submit" className="mc-btn" disabled={saving}>
                    <Save size={16} />
                    {saving ? 'Guardando…' : 'Guardar cambios'}
                  </button>
                </div>
              </form>
            </article>

            <article className="mc-order" aria-labelledby="pf-puntos">
              <div>
                <h2 className="pf__h" id="pf-puntos">
                  Mis puntos
                </h2>
                <p className="mc-order__meta">
                  Sumas puntos cuando pagas una compra y se ajustan si cancelas un
                  tiquete. El saldo nunca baja de 0.
                </p>
              </div>

              <div className="pf__score">
                <span className="pf__points">{safePoints(user.puntos_acumulados)}</span>
                <span className="pf__score-label">puntos acumulados</span>
              </div>

              <div className="pf__rows">
                {pointsRows.length === 0 ? (
                  <p className="pf-empty">Aún no hay compras pagadas que sumen puntos.</p>
                ) : (
                  pointsRows.map((o) => (
                    <div key={o.id_compra} className="mc-ticket">
                      <span className="mc-ticket__name">Compra {o.id_compra}</span>
                      <div className="mc-ticket__chips">
                        <span>{pointsNote(o)}</span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </article>
          </div>
        </section>

        <section className="glass mc__panel" aria-labelledby="pf-proximos">
          <h2 className="mc__title" id="pf-proximos">
            Próximos viajes
          </h2>

          {upcoming.length === 0 ? (
            <p className="pf-empty">
              No tienes viajes próximos. <a href="#inicio">Busca tu próximo viaje</a>.
            </p>
          ) : (
            <div className="mc__list">
              {upcoming.map(({ ticket }) => (
                <article key={ticket.id_tiquete} className="mc-order mc-order--ok">
                  <div className="mc-order__top">
                    <div>
                      <h3 className="mc-order__route">
                        {ticket.origen} → {ticket.destino}
                      </h3>
                      <p className="mc-order__meta">
                        <span className={badge(ticket.estado)}>{ticket.estado}</span>
                        {dateLabel(colombiaTime(ticket.salida))}
                        {' · '}
                        {clock(colombiaTime(ticket.salida))}
                      </p>
                    </div>
                  </div>

                  <div className="mc-ticket__chips">
                    <span>{ticket.nombre_pasajero}</span>
                    <span>{seatSummary(ticket)}</span>
                    <span>{ticket.codigo}</span>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        <section className="glass mc__panel" aria-labelledby="pf-pendientes">
          <h2 className="mc__title" id="pf-pendientes">
            Reservas pendientes de pago
          </h2>

          {pending.length === 0 ? (
            <p className="pf-empty">No tienes reservas pendientes de pago.</p>
          ) : (
            <div className="mc__list">
              {pending.map((o) => {
                const minutes = Math.max(
                  1,
                  Math.ceil((colombiaTime(o.fecha_expiracion) - now) / 60000),
                )

                return (
                  <article key={o.id_compra} className="mc-order mc-order--wait">
                    <div className="mc-order__top">
                      <div>
                        <h3 className="mc-order__route">Compra {o.id_compra}</h3>
                        <p className="mc-order__meta">
                          <span className="mc-badge mc-badge--wait">PENDIENTE</span>
                          Vence en {minutes} min
                        </p>
                      </div>

                      <div className="mc-order__total">{money(Number(o.total))}</div>
                    </div>

                    <div className="mc-pay__row">
                      <button type="button" className="mc-btn" onClick={() => go('cuenta')}>
                        Pagar en Mis viajes
                      </button>
                    </div>
                  </article>
                )
              })}
            </div>
          )}
        </section>

        <section className="glass mc__panel" aria-labelledby="pf-historial">
          <h2 className="mc__title" id="pf-historial">
            Historial reciente
          </h2>

          {history.length === 0 ? (
            <p className="pf-empty">Todavía no tienes compras.</p>
          ) : (
            <div className="mc__list">
              {history.map((o) => {
                const state = effectiveOrderState(
                  o.estado,
                  Math.max(0, Math.ceil((colombiaTime(o.fecha_expiracion) - now) / 1000)),
                )
                const first = o.tiquetes[0]
                const tone = stateTone(state)

                return (
                  <article
                    key={o.id_compra}
                    className={'mc-order' + (tone === 'neutral' ? '' : ' mc-order--' + tone)}
                  >
                    <div className="mc-order__top">
                      <div>
                        <h3 className="mc-order__route">
                          {first ? `${first.origen} → ${first.destino}` : `Compra ${o.id_compra}`}
                        </h3>
                        <p className="mc-order__meta">
                          <span className={badge(state)}>{state}</span>
                          Compra {o.id_compra} · {o.tiquetes.length}{' '}
                          {o.tiquetes.length === 1 ? 'tiquete' : 'tiquetes'}
                        </p>
                      </div>

                      <div className="mc-order__total">{money(Number(o.total))}</div>
                    </div>
                  </article>
                )
              })}
            </div>
          )}

          <p className="pf-card__hint">
            Para pagar, abandonar o cancelar usa{' '}
            <a href="#cuenta">Mis viajes</a>.
          </p>
        </section>
      </div>
    </main>
  )
}