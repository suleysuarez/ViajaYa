import { useState } from 'react'
import { Title, Empty, Notice } from '../components/UI'
import { seatsFor } from '../data/demo'
import type { Simulation } from '../data/demo'
import type { Trip } from '../types/travel'
import { day, money, clock, dateLabel, total } from '../utils/format'
import type { Catalog } from '../data/catalog'
const sections = [
  'Indicadores',
  'Rutas',
  'Buses',
  'Conductores',
  'Programación',
  'Despachos',
  'Compras',
  'Tiquetes',
  'Cancelaciones',
  'Pagos',
]
type Props = {
  demo: boolean
  data: Simulation
  catalog: Catalog
  setCatalog: (value: Catalog) => void
  saveTrips: (trips: Trip[]) => void
}
export function Admin({ demo, data, catalog, setCatalog, saveTrips }: Props) {
  const [tab, setTab] = useState('Indicadores'),
    [from, setFrom] = useState(day()),
    [until, setUntil] = useState(day(Date.now() + 7 * 86400000)),
    [message, setMessage] = useState(''),
    [edit, setEdit] = useState('')
  const period = (t: number) => day(t) >= from && day(t) <= until
  const trips = data.trips.filter((t) => period(t.departure) && !t.cancelled)
  const paid = data.orders.filter((o) => o.paidAt && period(o.paidAt))
  const refundsInPeriod = data.orders.flatMap(o => o.cancellations || []).filter(c => period(c.time))
  const sold = paid.reduce((n, o) => n + o.passengers.length, 0),
    cancelled = refundsInPeriod.length,
    gross = paid.reduce((n, o) => n + total(o.passengers), 0),
    refunds = refundsInPeriod.reduce((n, c) => n + c.amount, 0)
  const occupied = (t: Trip) =>
    seatsFor(t, data.orders).filter((s) => s.state === 'Ocupada').length
  const capacity = trips.reduce((n, t) => n + t.capacity, 0)
  const demand = trips.reduce<Record<string, number>>((stats, t) => {
    const key = t.origin + ' → ' + t.destination
    stats[key] = (stats[key] || 0) + occupied(t)
    return stats
  }, {})
  const metrics = [
    ['Ingresos netos', money(gross - refunds)],
    ['Tiquetes vendidos', sold],
    [
      'Ocupación',
      capacity
        ? Math.round(
            (trips.reduce((n, t) => n + occupied(t), 0) / capacity) * 100,
          ) + ' %'
        : '0 %',
    ],
    [
      'Salidas en 24 horas',
      trips.filter(
        (t) => t.departure > Date.now() && t.departure < Date.now() + 86400000,
      ).length,
    ],
    [
      'Viajes con ocupación < 30 %',
      trips.filter((t) => occupied(t) / t.capacity < 0.3).length,
    ],
    ['Cancelaciones del período', cancelled],
    [
      'Porcentaje cancelado',
      sold ? Math.round((cancelled / sold) * 100) + ' %' : '0 %',
    ],
    ['Reembolsos del período', money(refunds)],
    [
      'Ingreso medio por viaje',
      money(trips.length ? (gross - refunds) / trips.length : 0),
    ],
  ]
  const kind = tab in catalog ? (tab as keyof Catalog) : null
  const rows: string[][] = []
  if (tab === 'Compras')
    data.orders.forEach((o) =>
      rows.push([
        o.id,
        o.trip.destination,
        o.state,
        money(total(o.passengers)),
      ]),
    )
  if (tab === 'Pagos')
    data.payments.forEach((p) =>
      rows.push([p.purchase, p.method, p.result, clock(p.time)]),
    )
  if (tab === 'Tiquetes' || tab === 'Cancelaciones')
    data.orders
      .filter((o) => o.state === 'Pagada')
      .forEach((o) =>
        o.passengers
          .filter((p) => tab === 'Tiquetes' || o.cancelled.includes(p.seat))
          .forEach((p) =>
            rows.push([
              o.id,
              p.name,
              'Silla ' + p.seat,
              o.cancelled.includes(p.seat) ? 'Cancelado' : 'Activo',
            ]),
          ),
      )
  const editing = data.trips.find((t) => t.id === edit)
  return (
    <main className="wrap section">
      <Title label="Administración" title="Centro de operaciones" />
      <div className="tabs">
        {sections.map((s) => (
          <button
            key={s}
            aria-pressed={s === tab}
            onClick={() => {
              setTab(s)
              setMessage('')
              setEdit('')
            }}
          >
            {s}
          </button>
        ))}
      </div>
      {!demo ? (
        <Notice>
          Los datos y operaciones de {tab.toLowerCase()} estarán disponibles
          cuando el backend publique el contrato administrativo.
        </Notice>
      ) : (
        <>
          {tab === 'Indicadores' && (
            <>
              <div className="fields">
                <label>
                  Desde
                  <input
                    type="date"
                    value={from}
                    max={until}
                    onChange={(e) => setFrom(e.target.value)}
                  />
                </label>
                <label>
                  Hasta
                  <input
                    type="date"
                    min={from}
                    value={until}
                    onChange={(e) => setUntil(e.target.value)}
                  />
                </label>
              </div>
              <div className="metrics">
                {metrics.map(([label, value]) => (
                  <div className="card" key={label}>
                    <small>{label}</small>
                    <strong>{value}</strong>
                  </div>
                ))}
              </div>
              <div className="card">
                <h3>Demanda por ruta</h3>
                {Object.entries(demand)
                  .sort((a, b) => b[1] - a[1])
                  .map(([name, count]) => (
                    <p key={name}>
                      {name}{' '}
                      <meter
                        min={0}
                        max={Math.max(1, ...Object.values(demand))}
                        value={count}
                      />{' '}
                      {count} sillas vendidas
                    </p>
                  ))}
              </div>
            </>
          )}
          {kind && (
            <section className="card stack">
              <h2>{tab}</h2>
              <form
                key={tab + edit}
                className="inline"
                onSubmit={(e) => {
                  e.preventDefault()
                  const form = e.currentTarget
                  const fd = new FormData(form)
                  const value = String(fd.get('v')).trim()
                  const dest = String(fd.get('d') || '').trim()
                  const entry = kind === 'Rutas' ? value + ' → ' + dest : value
                  if (
                    !value ||
                    (kind === 'Rutas' && (!dest || dest === value)) ||
                    catalog[kind].some((x) => x === entry && x !== edit)
                  ) {
                    setMessage(
                      'Revisa los datos. El registro debe ser único y válido.',
                    )
                    return
                  }
                  setCatalog({
                    ...catalog,
                    [kind]: edit
                      ? catalog[kind].map((x) => (x === edit ? entry : x))
                      : [...catalog[kind], entry],
                  })
                  setEdit('')
                  form.reset()
                  setMessage('Catálogo de demostración actualizado.')
                }}
              >
                <label>
                  {kind === 'Rutas'
                    ? 'Origen'
                    : kind === 'Buses'
                      ? 'Placa'
                      : 'Nombre'}
                  <input
                    name="v"
                    required
                    defaultValue={edit.split(' → ')[0]}
                  />
                </label>
                {kind === 'Rutas' && (
                  <label>
                    Destino
                    <input
                      name="d"
                      required
                      defaultValue={edit.split(' → ')[1]}
                    />
                  </label>
                )}
                <button>{edit ? 'Guardar cambio' : 'Agregar'}</button>
              </form>
              {catalog[kind].map((item) => {
                const used = data.trips.some(
                  (t) =>
                    !t.cancelled &&
                    (t.bus === item ||
                      t.driver === item ||
                      t.origin + ' → ' + t.destination === item),
                )
                return (
                  <div className="ledger" key={item}>
                    <strong>{item}</strong>
                    <span>
                      {used ? (
                        <small>Asignado a viajes</small>
                      ) : (
                        <>
                          <button
                            className="secondary"
                            onClick={() => setEdit(item)}
                          >
                            Editar
                          </button>{' '}
                          <button
                            className="secondary"
                            onClick={() =>
                              setCatalog({
                                ...catalog,
                                [kind]: catalog[kind].filter((x) => x !== item),
                              })
                            }
                          >
                            Retirar
                          </button>
                        </>
                      )}
                    </span>
                  </div>
                )
              })}
            </section>
          )}
          {tab === 'Programación' && (
            <form
              key={edit}
              className="card stack"
              onSubmit={(e) => {
                e.preventDefault()
                const f = new FormData(e.currentTarget)
                const [origin, destination] = String(f.get('route')).split(
                  ' → ',
                )
                const bus = String(f.get('bus')),
                  driver = String(f.get('driver'))
                const departure = Date.parse(f.get('start') + ':00-05:00'),
                  arrival = Date.parse(f.get('end') + ':00-05:00')
                if (
                  !origin ||
                  !destination ||
                  departure <= Date.now() ||
                  arrival <= departure ||
                  data.trips.some(
                    (t) =>
                      t.id !== edit &&
                      !t.cancelled &&
                      (t.bus === bus || t.driver === driver) &&
                      t.departure < arrival &&
                      t.arrival > departure,
                  )
                ) {
                  setMessage(
                    'Revisa la ruta, las fechas y la disponibilidad del bus y conductor.',
                  )
                  return
                }
                const trip = {
                  id: edit || crypto.randomUUID(),
                  origin,
                  destination,
                  bus,
                  driver,
                  departure,
                  arrival,
                  price: Number(f.get('price')),
                  capacity: editing?.capacity || 16,
                }
                saveTrips(
                  edit
                    ? data.trips.map((t) => (t.id === edit ? trip : t))
                    : [...data.trips, trip],
                )
                setMessage('Programación de demostración guardada.')
                setEdit('')
                e.currentTarget.reset()
              }}
            >
              <h2>{edit ? 'Reasignar viaje' : 'Programar viaje'}</h2>
              <div className="fields">
                {(['Rutas', 'Buses', 'Conductores'] as const).map((k, i) => (
                  <label key={k}>
                    {k}
                    <select
                      required
                      name={['route', 'bus', 'driver'][i]}
                      defaultValue={
                        editing
                          ? [
                              editing.origin + ' → ' + editing.destination,
                              editing.bus,
                              editing.driver,
                            ][i]
                          : undefined
                      }
                    >
                      {catalog[k].map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>
              <div className="fields">
                {['start', 'end'].map((k, i) => (
                  <label key={k}>
                    {i ? 'Llegada' : 'Salida'} (Colombia)
                    <input
                      required
                      type="datetime-local"
                      name={k}
                      defaultValue={
                        editing
                          ? day(i ? editing.arrival : editing.departure) +
                            'T' +
                            clock(i ? editing.arrival : editing.departure)
                          : ''
                      }
                    />
                  </label>
                ))}
                <label>
                  Precio (COP)
                  <input
                    name="price"
                    required
                    type="number"
                    min="1"
                    defaultValue={editing?.price}
                  />
                </label>
              </div>
              <button>Guardar viaje</button>
            </form>
          )}
          {(tab === 'Despachos' || tab === 'Programación') && (
            <section className="card">
              <h2>Viajes programados</h2>
              {data.trips
                .filter((t) => tab === 'Despachos' || t.departure > Date.now())
                .sort((a, b) => a.departure - b.departure)
                .map((t) => (
                  <div className="ledger" key={t.id}>
                    <span>
                      <strong>
                        {t.origin} → {t.destination}
                      </strong>
                      <small>
                        {dateLabel(t.departure)} · {clock(t.departure)} ·{' '}
                        {t.bus} · {t.driver}
                      </small>
                    </span>
                    {t.cancelled ? (
                      'Cancelado'
                    ) : tab === 'Despachos' ? (
                      <span>{t.dispatch || 'Programado'}{' '}
                        {t.dispatch !== 'Finalizado' && <button disabled={t.departure > Date.now()} onClick={() =>
                          saveTrips(data.trips.map(v => v.id === t.id ? {...v, dispatch: t.dispatch === 'En curso' ? 'Finalizado' : 'En curso'} : v))
                        }>{t.dispatch === 'En curso' ? 'Finalizar viaje' : 'Registrar salida'}</button>}
                      </span>
                    ) : data.orders.some(
                        (o) =>
                          o.trip.id === t.id &&
                          ['Pagada', 'Pendiente'].includes(o.state),
                      ) ? (
                      'Con reservas o ventas'
                    ) : (
                      <span>
                        <button
                          className="secondary"
                          onClick={() => {
                            setTab('Programación')
                            setEdit(t.id)
                            window.scrollTo(0, 0)
                          }}
                        >
                          Reasignar
                        </button>{' '}
                        <button
                          className="secondary"
                          onClick={() =>
                            saveTrips(
                              data.trips.map((x) =>
                                x.id === t.id ? { ...x, cancelled: true } : x,
                              ),
                            )
                          }
                        >
                          Cancelar viaje
                        </button>
                      </span>
                    )}
                  </div>
                ))}
            </section>
          )}
          {['Compras', 'Pagos', 'Tiquetes', 'Cancelaciones'].includes(tab) &&
            (rows.length ? (
              <div className="table-scroll">
                <table>
                  <caption>{tab} de demostración</caption>
                  <thead>
                    <tr>
                      {(tab === 'Pagos'
                        ? ['Compra', 'Método', 'Resultado', 'Hora']
                        : tab === 'Compras'
                          ? ['Compra', 'Destino', 'Estado', 'Total']
                          : ['Compra', 'Pasajero', 'Silla', 'Estado']
                      ).map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={i}>
                        {r.map((v, j) => (
                          <td key={j}>{v}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <Empty title={'Sin ' + tab.toLowerCase()}>
                Los movimientos de prueba aparecerán aquí.
              </Empty>
            ))}
          {message && <Notice>{message}</Notice>}
        </>
      )}
    </main>
  )
}
