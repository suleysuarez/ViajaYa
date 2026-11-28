import { useState } from 'react'
import { Empty, Notice, Title, LinkButton } from '../components/UI'
import { refundRate } from '../data/demo'
import type { Member, Purchase } from '../types/travel'
import { dateLabel, clock, money, day, total } from '../utils/format'
export function Account({
  member,
  orders,
  demo,
  cancel,
  resume,
}: {
  member: Member
  orders: Purchase[]
  demo: boolean
  cancel: (id: string, seat: number) => void
  resume: (order: Purchase) => void
}) {
  const [tab, setTab] = useState('Próximos'),
    [confirm, setConfirm] = useState('')
  const filtered = orders.filter((o) =>
    tab === 'Reservas'
      ? o.state === 'Pendiente'
      : tab === 'Historial'
        ? true
        : o.state === 'Pagada' &&
          o.trip.departure > Date.now() &&
          o.cancelled.length < o.passengers.length,
  )
  return (
    <main className="wrap section">
      <Title label="Área del cliente" title={'Mis viajes'} />
      <p>
        {member.name}
        {member.email ? ' · ' + member.email : ''}
      </p>
      <LinkButton href="inicio">Consultar viajes</LinkButton>
      <div className="tabs">
        {['Próximos', 'Reservas', 'Historial', 'Perfil'].map((t) => (
          <button aria-pressed={tab === t} key={t} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>
      {tab === 'Perfil' ? (
        <section className="card">
          <h2>Mi perfil</h2>
          <p>Nombre: {member.name}</p>
          <p>Correo: {member.email || 'Perfil ficticio de demostración'}</p>
        </section>
      ) : !demo ? (
        <Notice>
          La consulta de compras y tiquetes está pendiente de integración con la
          API.
        </Notice>
      ) : !filtered.length ? (
        <Empty title="Sin viajes en esta sección">
          Las reservas y los tiquetes de esta sesión aparecerán aquí.
        </Empty>
      ) : (
        filtered.map((o) => (
          <article className="card stack" key={o.id}>
            <small>Compra {o.id}</small>
            <h2>
              {o.trip.origin} → {o.trip.destination}
            </h2>
            <p>
              {dateLabel(o.trip.departure)} · {clock(o.trip.departure)} ·{' '}
              {money(total(o.passengers))} · {o.state}
            </p>
            {o.state === 'Pendiente' && (
              <button onClick={() => resume(o)}>Continuar al pago</button>
            )}
            {o.passengers.map((p) => {
              const id = o.id + '-' + p.seat
              const cancelled = o.cancelled.includes(p.seat)
              return (
                <div className="ledger" key={id}>
                  <span>
                    <strong>{p.name}</strong>
                    <small>
                      Silla {p.seat} ·{' '}
                      {cancelled
                        ? 'Cancelado'
                        : o.state === 'Pagada'
                          ? o.trip.departure <= Date.now()
                            ? 'Viaje completado'
                            : 'Tiquete activo'
                          : o.state}
                    </small>
                  </span>
                  {o.state === 'Pagada' &&
                    !cancelled &&
                    o.trip.departure > Date.now() &&
                    (confirm === id ? (
                      <div>
                        <p>
                          Reembolso estimado al {day()}:{' '}
                          {money(p.price * refundRate(o.trip.departure))} (
                          {refundRate(o.trip.departure) * 100} %).
                        </p>
                        <button
                          onClick={() => {
                            cancel(o.id, p.seat)
                            setConfirm('')
                          }}
                        >
                          Confirmar cancelación
                        </button>{' '}
                        <button
                          className="secondary"
                          onClick={() => setConfirm('')}
                        >
                          Volver
                        </button>
                      </div>
                    ) : (
                      <button
                        className="secondary"
                        onClick={() => setConfirm(id)}
                      >
                        Cancelar tiquete
                      </button>
                    ))}
                </div>
              )
            })}
          </article>
        ))
      )}
    </main>
  )
}
