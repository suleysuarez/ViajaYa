import {useState,useEffect,useRef} from 'react'
import {Notice,Title,LinkButton,Empty} from '../components/UI'
import {apiRequest,type Token} from '../services/api'
import {money,clock,dateLabel} from '../utils/format'
type Ticket={clase_pasaje?:'NORMAL'|'PREMIUM'|null;id_tiquete:number;codigo:string;origen:string;destino:string;salida:string;nombre_pasajero:string;numero_silla:number;estado:string;valor:number}
type Order={id_compra:number;estado:string;total:number;fecha_expiracion:string;tiquetes:Ticket[];pagos:{id_pago:number;estado:string;metodo:string}[]}
export function MisCompras({token,selected}:{token:Token;selected:boolean}){
 const [orders,setOrders]=useState<Order[]>([]),[page,setPage]=useState(1),[reload,setReload]=useState(0),[error,setError]=useState(''),[loading,setLoading]=useState(true),[busy,setBusy]=useState(false),[now,setNow]=useState(Date.now)
 const [quote,setQuote]=useState<{id:number;monto_reembolso:number;porcentaje_reembolso:number}|null>(null)
 const lock=useRef(false)
 useEffect(()=>{let active=true;setLoading(true);apiRequest<Order[]>('/venta/mis-compras?size=20&page='+page,token).then(v=>{if(active)setOrders(v)}).catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setLoading(false)});return ()=>{active=false}},[token,page,reload])
 useEffect(()=>{if(!orders.some(o=>o.estado==='PENDIENTE'))return;const t=setInterval(()=>setNow(Date.now()),1000);return ()=>clearInterval(t)},[orders])
 async function action(path:string,body?:unknown){if(lock.current)return;lock.current=true;setBusy(true);setError('');try{await apiRequest(path,token,'POST',body);setQuote(null)}catch(e){setError((e as Error).message)}finally{setReload(n=>n+1);setBusy(false);lock.current=false}}
 return <main className="wrap section"><Title label="Área del cliente" title="Mis viajes"/><LinkButton href={selected?'comprar':'inicio'}>{selected?'Volver al viaje seleccionado':'Buscar viajes'}</LinkButton>
 {error&&<Notice>{error}</Notice>}{loading?<p role="status">Cargando compras…</p>:!orders.length?<Empty title="Sin compras en esta página">Las reservas y los tiquetes aparecerán aquí.</Empty>:orders.map(o=>{
 const t=o.tiquetes[0],remaining=Math.max(0,Math.ceil((Date.parse(o.fecha_expiracion+'-05:00')-now)/1000)),pending=o.pagos.find(p=>p.estado==='PENDIENTE')
 return <article className="card stack" key={o.id_compra}><h2>{t.origen} → {t.destino}</h2><p>Compra {o.id_compra} · {dateLabel(Date.parse(t.salida+'-05:00'))} · {clock(Date.parse(t.salida+'-05:00'))} · {money(o.total)} · {o.estado==='PENDIENTE'&&!remaining?'EXPIRADA':o.estado}</p>
 {o.estado==='PENDIENTE'&&remaining>0&&<form className="card stack" onSubmit={e=>{e.preventDefault();const v=new FormData(e.currentTarget);void action(pending?'/venta/pagos/'+pending.id_pago+'/simular-resultado':'/venta/compras/'+o.id_compra+'/pagos',{...(!pending&&{metodo:v.get('metodo')}),resultado_simulado:v.get('resultado')})}}>
 <p>Pago de demostración · Reserva válida por {Math.floor(remaining/60)}:{String(remaining%60).padStart(2,'0')}</p>
 <label>Método<select name="metodo" disabled={!!pending} defaultValue={pending?.metodo||'TARJETA'}><option>TARJETA</option><option>PSE</option></select></label>
 <label>Resultado simulado<select name="resultado"><option>APROBADO</option><option>RECHAZADO</option>{!pending&&<option>PENDIENTE</option>}</select></label><button disabled={busy}>{pending?'Resolver pago pendiente':'Simular pago'}</button>
 <button disabled={busy} type="button" className="secondary" onClick={()=>void action('/venta/compras/'+o.id_compra+'/abandonar')}>Abandonar reserva</button></form>}
 {o.tiquetes.map(t=><div className="ledger" key={t.id_tiquete}><span>{t.nombre_pasajero} · Silla {t.numero_silla}{t.clase_pasaje && ' · '+(t.clase_pasaje==='PREMIUM'?'Premium':'Normal')} · {money(t.valor)}<small>{t.codigo} · {t.estado}</small></span>
 {t.estado==='ACTIVO'&&Date.parse(t.salida+'-05:00')>now&&(quote?.id===t.id_tiquete?<div><p>Reembolso del {quote.porcentaje_reembolso}% · {money(quote.monto_reembolso)}</p><button disabled={busy} onClick={()=>void action('/venta/tiquetes/'+t.id_tiquete+'/cancelar')}>Confirmar cancelación</button> <button onClick={()=>setQuote(null)}>Volver</button></div>:<button disabled={busy} onClick={async()=>{try{const q=await apiRequest<{monto_reembolso:number;porcentaje_reembolso:number}>('/venta/tiquetes/'+t.id_tiquete+'/reembolso-estimado',token);setQuote({id:t.id_tiquete,...q})}catch(e){setError((e as Error).message)}}}>Cancelar tiquete</button>)}</div>)}</article>})}
 <div className="inline"><button disabled={page===1||loading} onClick={()=>setPage(p=>p-1)}>Anterior</button><span>Página {page}</span><button disabled={orders.length<20||loading} onClick={()=>setPage(p=>p+1)}>Siguiente</button></div></main>
}
