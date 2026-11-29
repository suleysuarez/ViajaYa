import {useEffect, useState} from 'react'
import {Notice, Title, LinkButton} from '../components/UI'
import {travelApi} from '../services/api'
import type {Trip, Seat} from '../types/travel'
import {dateLabel, clock, money} from '../utils/format'

export function SeatMap({trip}: {trip:Trip}) {
  const [seats,setSeats]=useState<Seat[]>([])
  const [error,setError]=useState('')
  const [loading,setLoading]=useState(true)
  const [attempt,setAttempt]=useState(0)
  useEffect(()=>{
    let active=true
    setLoading(true)
    setError('')
    travelApi.seats(trip.id)
      .then(list=>{if(active)setSeats(list)})
      .catch(e=>{if(active)setError(e.message)})
      .finally(()=>{if(active)setLoading(false)})
    return ()=>{active=false}
  },[trip.id,attempt])
  return <main className="wrap narrow section">
    <Title label="Sillas del viaje" title={trip.origin+' → '+trip.destination}/>
    <p>{dateLabel(trip.departure)} · {clock(trip.departure)}</p>
    {loading ? <p role="status">Cargando disponibilidad…</p> : error ?
      <><Notice>{error}</Notice><button onClick={()=>setAttempt(n=>n+1)}>Reintentar</button></> :
      <section className="card stack"><h2>Disponibilidad</h2>
        {seats.length===0 && <p>Este bus aún no tiene sillas registradas.</p>}
        {seats.map(s=><div className="ledger" key={s.number}><strong>Silla {s.number}</strong>
          <span>{s.premium?'Preferencial':'Estándar'} · {money(trip.price+s.surcharge)} · {s.state}</span></div>)}
        <Notice>La venta estará disponible cuando se habilite el servicio de reservas.</Notice>
      </section>}
    <LinkButton href="inicio">Volver al buscador</LinkButton>
  </main>
}
