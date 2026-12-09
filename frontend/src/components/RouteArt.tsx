import busVideo from '../assets/videos/bus-transparent.webm'
import './dest-art.css'

/**
 * Video decorativo del encabezado de Destinos, en bucle y sin sonido.
 *
 * La antigua ruta, el destello y el pin estáticos ya no se renderizan.
 */
export function RouteArt() {
  return (
    <div className="dest-art" aria-hidden="true">
      <video
        className="dest-art__bus"
        src={busVideo}
        autoPlay
        loop
        muted
        playsInline
        preload="auto"
      />
    </div>
  )
}