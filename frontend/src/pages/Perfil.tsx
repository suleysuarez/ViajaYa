/* =============================================================================
   PERFIL DEL CLIENTE
   -----------------------------------------------------------------------------
   Datos personales (teléfono y documento con validación por campo), saldo de
   puntos, próximos viajes, reservas pendientes de pago e historial reciente.
   Todo viene del backend: GET /acceso/me y GET /venta/mis-compras.
   Estilos: ./Perfil.css (prefijo .pf-) y las etiquetas .mc-badge de MisCompras.
   ============================================================================= */

import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Award, ArrowRight, BusFront, CheckCircle, CircleAlert, Camera, ImagePlus, RotateCcw, Save, Search, Trash2, UserRound } from 'lucide-react'

import { ApiError, apiRequest, type Token } from '../services/api'
import { apiErrorMessage } from '../utils/errors'
import { clock, colombiaTime, dateLabel, go, money } from '../utils/format'
import { stateTone } from '../utils/orders'
import {
  DOCUMENT_TYPES,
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

type PerfilProps = { token: Token; profileImageUrl?: string; updateProfileImage?: (file: File) => Promise<void>; removeProfileImage?: () => Promise<void> }

export function Perfil({ token, profileImageUrl, updateProfileImage, removeProfileImage }: PerfilProps) {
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
  const [pointsPage, setPointsPage] = useState(1)
  const [photoBusy, setPhotoBusy] = useState(false)
  const [photoError, setPhotoError] = useState('')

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

  const upcoming = upcomingTickets(orders, now).slice(0, 5)
  const pending = pendingOrders(orders, now)
  const pointsRows = orders.filter((o) => pointsNote(o))
  const pointsPageSize = 4
  const pointsPages = Math.max(1, Math.ceil(pointsRows.length / pointsPageSize))
  const visiblePoints = pointsRows.slice((pointsPage - 1) * pointsPageSize, pointsPage * pointsPageSize)
  const initials = `${user.nombre?.[0] ?? ''}${user.apellido?.[0] ?? ''}`.toUpperCase()

  return (
    <main className="mc pf">
      <div className="mc__inner">
        <section className="glass mc__panel pf__profile-panel" aria-labelledby="pf-titulo">
          <div className="pf__identity">
            <div className="pf__identity-main">
              <div className="pf__avatar-wrap">
                <div className="pf__avatar" aria-hidden="true">{profileImageUrl ? <img src={profileImageUrl} alt="" /> : initials || <UserRound size={25} />}</div>
                {updateProfileImage && <label className="pf__avatar-camera" title="Cambiar foto de perfil">
                  <Camera size={13} />
                  <input aria-label="Seleccionar foto de perfil" type="file" accept="image/png,image/jpeg,image/webp" disabled={photoBusy} onChange={async (event) => {
                    const file = event.currentTarget.files?.[0]; event.currentTarget.value = ''
                    if (!file) return
                    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 5 * 1024 * 1024) { setPhotoError('Selecciona una imagen PNG, JPG o WebP de máximo 5 MB.'); return }
                    setPhotoBusy(true); setPhotoError('')
                    try { await updateProfileImage(file) } catch { setPhotoError('No se pudo actualizar la foto. Inténtalo de nuevo.') } finally { setPhotoBusy(false) }
                  }} />
                </label>}
              </div>
              <div className="pf__identity-copy">
                <div className="pf__eyebrow"><i /> Tu cuenta <span>·</span> Mi perfil</div>
                <h1 id="pf-titulo">{user.nombre} {user.apellido}</h1>
                <p>{user.correo}</p>
                {updateProfileImage && <div className="pf__photo-actions">
                  <label className="mc-btn mc-btn--ghost pf__photo-button">
                    <ImagePlus size={14} /> {photoBusy ? 'Actualizando…' : profileImageUrl ? 'Cambiar foto' : 'Agregar foto'}
                    <input aria-label="Seleccionar foto de perfil" type="file" accept="image/png,image/jpeg,image/webp" disabled={photoBusy} onChange={async (event) => {
                      const file = event.currentTarget.files?.[0]; event.currentTarget.value = ''
                      if (!file) return
                      if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 5 * 1024 * 1024) { setPhotoError('Selecciona una imagen PNG, JPG o WebP de máximo 5 MB.'); return }
                      setPhotoBusy(true); setPhotoError('')
                      try { await updateProfileImage(file) } catch { setPhotoError('No se pudo actualizar la foto. Inténtalo de nuevo.') } finally { setPhotoBusy(false) }
                    }} />
                  </label>
                  {profileImageUrl && removeProfileImage && <button type="button" className="pf__remove-photo" disabled={photoBusy} onClick={async () => {
                    setPhotoBusy(true); setPhotoError('')
                    try { await removeProfileImage() } catch { setPhotoError('No se pudo eliminar la foto. Inténtalo de nuevo.') } finally { setPhotoBusy(false) }
                  }}><Trash2 size={14} /> Eliminar</button>}
                  <span className="pf__photo-hint">JPG, PNG o WebP · máximo 5 MB</span>
                </div>}
                {photoError && <span className="pf-field__error" role="alert">{photoError}</span>}
              </div>
            </div>
            <div className="pf__identity-actions">
              <button type="button" className="mc-btn mc-btn--ghost" onClick={() => go('cuenta')}>
                Ir a Mis viajes <ArrowRight size={16} />
              </button>
              <button type="button" className="mc-btn" onClick={() => go('inicio')}>
                <Search size={16} /> Buscar otro viaje
              </button>
            </div>
          </div>

          <div className="pf__grid">
            <article className="mc-order pf__card pf__data-card" aria-labelledby="pf-datos">
              <div>
                <h2 className="pf__h" id="pf-datos">
                  Mis datos
                </h2>
                <p className="mc-order__meta">Información usada para emitir tus tiquetes intermunicipales.</p>
                <div className="pf__email"><label htmlFor="pf-correo">Correo electrónico</label><input id="pf-correo" value={user.correo} readOnly /></div>
              </div>

              <form className="pf-form" onSubmit={save} noValidate>
                <div className="pf-field">
                  <label htmlFor="pf-telefono">Teléfono celular</label>
                  <div className="pf__phone"><span aria-hidden="true">+57</span><input
                    id="pf-telefono"
                    aria-label="Teléfono"
                    name="telefono"
                    inputMode="tel"
                    autoComplete="tel"
                    value={values.telefono}
                    maxLength={20}
                    aria-invalid={Boolean(fieldErrors.telefono)}
                    aria-describedby={fieldErrors.telefono ? 'pf-telefono-error' : undefined}
                    onChange={(e) => change('telefono', e.target.value)}
                  /></div>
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

            <article className="mc-order pf__card pf__points-card" aria-labelledby="pf-puntos">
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
                <div><span className="pf__score-label">Puntos acumulados</span><div className="pf__score-total"><span className="pf__points">{safePoints(user.puntos_acumulados)}</span><span className="pf__active">Activos</span></div></div>
                <span className="pf__award"><Award size={25} /></span>
              </div>

              <div className="pf__rows">
                {pointsRows.length === 0 ? (
                  <p className="pf-empty">Aún no hay compras pagadas que sumen puntos.</p>
                ) : (
                  visiblePoints.map((o) => (
                    <div key={o.id_compra} className="mc-ticket">
                      <span className="mc-ticket__name">Compra {o.id_compra}</span>
                      <div className="mc-ticket__chips"><span>{pointsNote(o)}</span></div>
                      <details className="pf__points-detail">
                        <summary>¿Por qué tengo estos puntos?</summary>
                        <p>Compra {o.id_compra}: se acreditaron {safePoints(o.puntos_ganados)} {safePoints(o.puntos_ganados) === 1 ? 'punto' : 'puntos'} al confirmarse el pago.</p>
                        {o.tiquetes.some((t) => t.estado === 'CANCELADO') && <p>Se ajustó el saldo porque {o.tiquetes.filter((t) => t.estado === 'CANCELADO').length} tiquete(s) de esta compra fueron cancelados.</p>}
                        <p>El saldo acumulado nunca puede ser inferior a cero.</p>
                      </details>
                    </div>
                  ))
                )}
              </div>
              {pointsRows.length > pointsPageSize && <div className="pf__pagination" aria-label="Paginación de movimientos de puntos">
                <span>Mostrando {(pointsPage - 1) * pointsPageSize + 1}–{Math.min(pointsPage * pointsPageSize, pointsRows.length)} de {pointsRows.length}</span>
                <div><button type="button" disabled={pointsPage === 1} onClick={() => setPointsPage((p) => Math.max(1, p - 1))}>Anterior</button><span>{pointsPage} / {pointsPages}</span><button type="button" disabled={pointsPage === pointsPages} onClick={() => setPointsPage((p) => Math.min(pointsPages, p + 1))}>Siguiente</button></div>
              </div>}
            </article>
          </div>
        </section>

        <section className="glass mc__panel pf__upcoming-panel" aria-labelledby="pf-proximos">
          <div className="pf__section-head"><h2 className="mc__title" id="pf-proximos">Próximos viajes</h2><button type="button" className="pf__text-link" onClick={() => go('cuenta')}>Ver todos en Mis viajes <ArrowRight size={15} /></button></div>

          {upcoming.length === 0 ? (
            <div className="pf-empty pf__empty-trips"><BusFront size={23} /><div><strong>No tienes viajes próximos</strong><p>Cuando tengas un tiquete confirmado, aparecerá aquí.</p></div><button type="button" className="mc-btn" onClick={() => go('inicio')}>Buscar un viaje</button></div>
          ) : (
            <div className="mc__list">
              {upcoming.map(({ ticket }) => (
                <article key={ticket.id_tiquete} className="mc-order mc-order--ok pf__trip-row">
                  <div className="pf__trip-icon"><BusFront size={20} /></div>
                  <div className="pf__trip-content"><div className="mc-order__top">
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
                    <span>{seatSummary(ticket)}</span>
                    <span>Tiquete {ticket.codigo}</span>
                  </div></div>
                  <button type="button" className="mc-btn mc-btn--ghost pf__ticket-button" onClick={() => go('cuenta')}>Ver tiquete</button>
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


      </div>
    </main>
  )
}