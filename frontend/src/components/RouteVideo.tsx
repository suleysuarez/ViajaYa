import { useEffect, useState } from 'react'
import videoMp4 from '../assets/videos/destinos-bus.mp4'
import videoWebm from '../assets/videos/destinos-bus.webm'
import poster from '../assets/images/destinos-bus-poster.webp'
import './route-video.css'

const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  typeof window.matchMedia === 'function' &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches

/**
 * Animación del encabezado de Destinos (bus rumbo al pin), en video corto,
 * silencioso y en bucle. Es decorativa (aria-hidden). Con «reducir movimiento»
 * del sistema solo se muestra la imagen fija, sin reproducir el video.
 */
export function RouteVideo() {
  const [still, setStill] = useState(prefersReducedMotion)

  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const query = window.matchMedia('(prefers-reduced-motion: reduce)')
    const update = () => setStill(query.matches)
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])

  return (
    <div className="dest-video" aria-hidden="true">
      {still ? (
        <img src={poster} alt="" width={960} height={540} decoding="async" />
      ) : (
        <video
          autoPlay
          loop
          muted
          playsInline
          preload="auto"
          poster={poster}
          width={960}
          height={540}
          tabIndex={-1}
          disablePictureInPicture
        >
          <source src={videoWebm} type="video/webm" />
          <source src={videoMp4} type="video/mp4" />
        </video>
      )}
    </div>
  )
}
