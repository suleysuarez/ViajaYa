import {useEffect, useState,useRef} from 'react'
import {Notice, Title, LinkButton} from '../components/UI'
import {travelApi,apiRequest,type Token} from '../services/api'
import type {Trip, Seat} from '../types/travel'
import {dateLabel, clock, money,go} from '../utils/format'

export function SeatMap({trip,token}:{trip:Trip;token?:Token}) {
  const [seats,setSeats]=useState<Seat[]>([]),[error,setError]=useState(''),[loading,setLoading]=useState(true),[attempt,setAttempt]=useState(0)
  const [selected,setSelected]=useState<number[]>([]),[busy,setBusy]=useState(false)
  const locked=useRef(false)
  useEffect(()=>{let active=true;setLoading(true)
    travelApi.seats(trip.id).then(list=>{if(active){setSeats(list);setSelected(previous=>previous.filter(id=>list.some(s=>s.id===id&&s.state==='Libre')))}})
      .catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setLoading(false)})
    return ()=>{active=false}
  },[trip.id,attempt])
  return <main className="wrap narrow section"><Title label="Sillas del viaje" title={trip.origin+' → '+trip.destination}/>
    <p>{dateLabel(trip.departure)} · {clock(trip.departure)}</p>
    {error&&<Notice>{error}</Notice>}{loading?<p role="status">Cargando disponibilidad…</p>:<form className="card stack" onSubmit={async e=>{
      e.preventDefault();if(locked.current||!token)return;locked.current=true;setBusy(true);setError('')
      const values=new FormData(e.currentTarget)
      try{await apiRequest('/venta/compras',token,'POST',{id_viaje:Number(trip.id),pasajeros:selected.map(id=>({id_silla:id,nombre:values.get('nombre'+id),documento:values.get('documento'+id)}))});go('cuenta')}
      catch(ex){setError((ex as Error).message);setAttempt(n=>n+1)}
      finally{locked.current=false;setBusy(false)}
    }}><h2>Disponibilidad</h2><p>Normal incluye una silla estándar. Premium incluye una silla más amplia y reclinable con recargo. Cada silla muestra el precio final por pasajero.</p>
    <div className="seats">{seats.map(s=><button type="button" key={s.number} title={s.state} aria-pressed={selected.includes(s.id!)} disabled={!token||s.state!=='Libre'||busy||(!selected.includes(s.id!)&&selected.length>=5)} onClick={()=>setSelected(old=>old.includes(s.id!)?old.filter(i=>i!==s.id):[...old,s.id!])}>
    {s.number} · {s.state}{s.premium?' · Premium':' · Normal'} · {money(trip.price+s.surcharge)}</button>)}</div>
    {token? <>{selected.map(id=><fieldset key={id}><legend>Silla {seats.find(s=>s.id===id)?.number} · {seats.find(s=>s.id===id)?.premium?'Premium':'Normal'}</legend><label>Nombre del pasajero<input name={'nombre'+id} required maxLength={100}/></label><label>Documento<input name={'documento'+id} required maxLength={15}/></label></fieldset>)}
      {selected.length>0&&<strong>Total {money(seats.filter(s=>selected.includes(s.id!)).reduce((n,s)=>n+trip.price+s.surcharge,0))}</strong>}
      <button disabled={!selected.length||busy}>Confirmar reserva</button></>:<LinkButton href="ingresar">Iniciar sesión para reservar</LinkButton>}
    <button type="button" className="secondary" disabled={busy} onClick={()=>{setError('');setAttempt(n=>n+1)}}>Actualizar sillas</button></form>}
    <LinkButton href="inicio">Volver al buscador</LinkButton></main>
}
