import busImage from '../assets/images/dest-art-bus.webp'
import pinImage from '../assets/images/dest-art-pin.webp'
import sparkleImage from '../assets/images/dest-art-sparkle.webp'
import './dest-art.css'

/**
 * Ilustración animada del encabezado de Destinos: un bus que avanza por una
 * ruta punteada hacia un pin. Es decorativa (aria-hidden) y las animaciones se
 * apagan con «reducir movimiento» del sistema.
 *
 * Las capas salen de la ilustración original y se ubican con porcentajes sobre
 * un lienzo de 1730 × 500, así que escalan con el ancho del contenedor.
 */
export function RouteArt() {
  return (
    <div className="dest-art" aria-hidden="true">
      {/* Trayecto punteado: los guiones avanzan del bus hacia el pin */}
      <svg className="dest-art__path" viewBox="0 0 1730 500" preserveAspectRatio="none">
        <path d="M950 367 C 1040 375, 1120 310, 1220 255 S 1380 195, 1460 212 S 1550 230, 1582 242" />
      </svg>

      <img
        className="dest-art__sparkle"
        src={sparkleImage}
        alt=""
        width={141}
        height={169}
        decoding="async"
      />
      <img
        className="dest-art__bus"
        src={busImage}
        alt=""
        width={932}
        height={424}
        decoding="async"
      />
      <img
        className="dest-art__pin"
        src={pinImage}
        alt=""
        width={192}
        height={279}
        decoding="async"
      />
    </div>
  )
}