import { useEffect, useRef, useState } from 'react'
import {
  Bus, ChartColumn, Download, FileSpreadsheet, FileText, Route, ShoppingCart, Users, Wallet,
} from 'lucide-react'
import { apiBase, apiRequest, type Token } from '../services/api'
import { day } from '../utils/format'
import { Notice } from '../components/UI'
import './gestion-reportes.css'

const reports = [
  { id: 'ventas', title: 'Ventas y compras', description: 'Compras, tiquetes registrados, valores y puntos por fecha de compra.', icon: ShoppingCart },
  { id: 'viajes', title: 'Programación de viajes', description: 'Salidas, rutas, buses, conductores, tarifas y estados.', icon: Bus },
  { id: 'pasajeros', title: 'Listado de pasajeros', description: 'Pasajeros con tiquetes activos, silla, clase y código.', icon: Users },
  { id: 'financiero', title: 'Movimientos financieros', description: 'Pagos simulados aprobados, reembolsos e ingresos netos del período.', icon: Wallet },
  { id: 'ocupacion', title: 'Ocupación de viajes', description: 'Capacidad y tiquetes activos por viaje; excluye viajes cancelados.', icon: ChartColumn },
  { id: 'clientes', title: 'Clientes registrados', description: 'Clientes por fecha de registro y sus puntos acumulados actuales.', icon: Users },
] as const

type Report = typeof reports[number]['id']
type Format = 'pdf' | 'xlsx'
type Ruta = { id_ruta: number; origen: string; destino: string }
type Viaje = Ruta & { id_viaje: number; id_bus: number; fecha_salida: string; hora_salida: string }
type BusRow = { id_bus: number; placa: string }

export function GestionReportes({ token }: { token: Token }) {
  const [desde, setDesde] = useState(() => day().slice(0, 8) + '01')
  const [hasta, setHasta] = useState(() => day())
  const [ruta, setRuta] = useState('')
  const [viaje, setViaje] = useState('')
  const [bus, setBus] = useState('')
  const [rutas, setRutas] = useState<Ruta[]>([])
  const [viajes, setViajes] = useState<Viaje[]>([])
  const [buses, setBuses] = useState<BusRow[]>([])
  const [loading, setLoading] = useState(true)
  const [catalogError, setCatalogError] = useState('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const lock = useRef(false)

  useEffect(() => {
    let active = true
    setLoading(true)
    setCatalogError('')
    Promise.all([
      apiRequest<Ruta[]>('/programacion/admin/rutas', token),
      apiRequest<Viaje[]>('/programacion/admin/viajes', token),
      apiRequest<BusRow[]>('/programacion/admin/buses', token),
    ]).then(([r, v, b]) => {
      if (!active) return
      setRutas(r)
      setViajes(v)
      setBuses(b)
    }).catch(() => {
      if (active) setCatalogError('No se pudieron cargar los filtros de ruta, bus y viaje. Puedes exportar por fecha.')
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  }, [token])

  const opcionesViajes = viajes.filter(v =>
    (!ruta || String(v.id_ruta) === ruta) && (!bus || String(v.id_bus) === bus),
  )
  const periodoValido = Boolean(desde && hasta && desde <= hasta &&
    Date.parse(hasta) - Date.parse(desde) <= 365 * 86400000)

  async function descargar(tipo: Report, formato: Format) {
    if (lock.current || !periodoValido) return
    lock.current = true
    setBusy(tipo + formato)
    setError('')
    setSuccess('')
    try {
      const jwt = await token()
      if (!jwt) throw new Error('Inicia sesión nuevamente para descargar reportes.')
      if (!apiBase) throw new Error('Configura la dirección del backend.')
      const params = new URLSearchParams({ formato, desde, hasta })
      if (tipo !== 'clientes') {
        if (ruta) params.set('ruta', ruta)
        if (viaje) params.set('viaje', viaje)
        if (bus) params.set('bus', bus)
      }
      const response = await fetch(`${apiBase}/admin/reportes/${tipo}?${params}`, {
        headers: { Authorization: `Bearer ${jwt}` },
        cache: 'no-store',
      })
      if (!response.ok) {
        const result = await response.json().catch(() => ({}))
        throw new Error(typeof result.detail === 'string' ? result.detail :
          result.mensaje || 'No se pudo generar el reporte. Revisa los filtros.')
      }
      const expected = formato === 'pdf' ? 'application/pdf' :
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
      if (!response.headers.get('Content-Type')?.includes(expected)) {
        throw new Error('El servidor no devolvió un archivo válido.')
      }
      const url = URL.createObjectURL(await response.blob())
      const link = document.createElement('a')
      link.href = url
      link.download = `ViajaYa-${tipo}-${desde}-${hasta}.${formato}`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
      setSuccess('Archivo generado y enviado al navegador para su descarga.')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo descargar el reporte.')
    } finally {
      setBusy('')
      lock.current = false
    }
  }

  return (
    <section className="reportes-module" aria-label="Reportes administrativos">
      <div className="card reportes-filter">
        <div className="reportes-heading">
          <Route size={22} />
          <div><h2>Configurar informe</h2><p>Selecciona un período y los filtros opcionales.</p></div>
        </div>
        <div className="reportes-fields">
          <label>Desde<input type="date" value={desde} max={hasta || undefined} disabled={!!busy} onChange={e => setDesde(e.target.value)} /></label>
          <label>Hasta<input type="date" value={hasta} min={desde || undefined} disabled={!!busy} onChange={e => setHasta(e.target.value)} /></label>
          <label>Ruta<select value={ruta} disabled={loading || !!busy || !!catalogError} onChange={e => { setRuta(e.target.value); setViaje('') }}>
            <option value="">Todas las rutas</option>
            {rutas.map(r => <option key={r.id_ruta} value={r.id_ruta}>{r.origen} → {r.destino}</option>)}
          </select></label>
          <label>Bus<select value={bus} disabled={loading || !!busy || !!catalogError} onChange={e => { setBus(e.target.value); setViaje('') }}>
            <option value="">Todos los buses</option>
            {buses.map(b => <option key={b.id_bus} value={b.id_bus}>{b.placa}</option>)}
          </select></label>
          <label>Viaje<select value={viaje} disabled={loading || !!busy || !!catalogError} onChange={e => setViaje(e.target.value)}>
            <option value="">Todos los viajes</option>
            {opcionesViajes.map(v => <option key={v.id_viaje} value={v.id_viaje}>#{v.id_viaje} · {v.origen} → {v.destino} · {v.fecha_salida} {v.hora_salida.slice(0, 5)}</option>)}
          </select></label>
        </div>
        <p className="reportes-note">Máximo 366 días y 5.000 registros por archivo. El reporte de clientes solo utiliza fechas. Las fechas corresponden a Colombia.</p>
        {!periodoValido && <Notice>Selecciona un período válido de hasta 366 días.</Notice>}
        {catalogError && <Notice>{catalogError}</Notice>}
      </div>
      {error && <Notice>{error}</Notice>}
      {success && <p className="gestion-success" role="status">{success}</p>}
      <div className="reportes-grid">
        {reports.map(report => {
          const Icon = report.icon
          return (
            <article key={report.id} className="card reportes-card">
              <div className="reportes-icon"><Icon size={25} /></div>
              <h3>{report.title}</h3>
              <p>{report.description}</p>
              <div className="reportes-buttons">
                <button type="button" className="gestion-secondary reportes-pdf" disabled={!periodoValido || !!busy} onClick={() => void descargar(report.id, 'pdf')}>
                  <FileText size={18} /> {busy === report.id + 'pdf' ? 'Generando…' : 'PDF'} <Download size={15} />
                </button>
                <button type="button" className="gestion-secondary reportes-excel" disabled={!periodoValido || !!busy} onClick={() => void descargar(report.id, 'xlsx')}>
                  <FileSpreadsheet size={18} /> {busy === report.id + 'xlsx' ? 'Generando…' : 'Excel'} <Download size={15} />
                </button>
              </div>
            </article>
          )
        })}
      </div>
      <p className="reportes-note">Uso administrativo. Los archivos pueden contener información personal; guárdalos en un lugar seguro.</p>
    </section>
  )
}
