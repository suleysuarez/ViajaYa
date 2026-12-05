import { useEffect, useState } from 'react'
import { ImagePlus, LoaderCircle, Trash2, Upload } from 'lucide-react'

import { apiRequest, type Token } from '../services/api'
import { cloudinaryUrl } from '../utils/cloudinary'
import './subida-imagen.css'

type TipoImagen = 'destino' | 'bus'

type FirmaImagen = {
  cloud_name: string
  api_key: string
  timestamp: number
  firma: string
  carpeta: string
  parametro_carpeta: 'folder' | 'asset_folder'
  formatos_permitidos: string[]
  max_bytes: number
}

type ImagenGuardada = {
  imagen_public_id: string | null
  imagen_url: string | null
}

type ImagenCloudinary = {
  public_id: string
  secure_url: string
}

type Props = {
  tipo: TipoImagen
  id: number
  token: Token
  imagenPublicId: string | null
  imagenUrl: string | null
  alt: string
  onSaved: (imagen: ImagenGuardada) => void
}

function subirACloudinary(
  file: File,
  firma: FirmaImagen,
  onProgress: (value: number) => void,
): Promise<ImagenCloudinary> {
  const data = new FormData()
  data.append('file', file)
  data.append('api_key', firma.api_key)
  data.append('timestamp', String(firma.timestamp))
  data.append('signature', firma.firma)
  data.append(firma.parametro_carpeta, firma.carpeta)
  data.append('allowed_formats', firma.formatos_permitidos.join(','))

  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest()
    request.open(
      'POST',
      `https://api.cloudinary.com/v1_1/${encodeURIComponent(firma.cloud_name)}/image/upload`,
    )
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        onProgress(Math.round((event.loaded / event.total) * 100))
      }
    }
    request.onload = () => {
      let response: Record<string, unknown> = {}
      try {
        response = JSON.parse(request.responseText) as Record<string, unknown>
      } catch {
        reject(new Error('Cloudinary devolvió una respuesta inválida.'))
        return
      }
      if (request.status >= 200 && request.status < 300) {
        const publicId = response.public_id
        const secureUrl = response.secure_url
        if (typeof publicId === 'string' && typeof secureUrl === 'string') {
          resolve({ public_id: publicId, secure_url: secureUrl })
          return
        }
      }
      const cloudinaryError = response.error as { message?: string } | undefined
      reject(new Error(cloudinaryError?.message || 'No se pudo subir la imagen.'))
    }
    request.onerror = () => reject(new Error('No se pudo conectar con Cloudinary.'))
    request.onabort = () => reject(new Error('La carga de la imagen fue cancelada.'))
    request.send(data)
  })
}

export function SubidaImagen({
  tipo,
  id,
  token,
  imagenPublicId,
  imagenUrl,
  alt,
  onSaved,
}: Props) {
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [imageFailed, setImageFailed] = useState(false)
  const [dragging, setDragging] = useState(false)

  useEffect(() => {
    if (!file) {
      setPreview(null)
      return
    }
    const objectUrl = URL.createObjectURL(file)
    setPreview(objectUrl)
    return () => URL.revokeObjectURL(objectUrl)
  }, [file])

  useEffect(() => {
    setImageFailed(false)
  }, [imagenUrl])

  const endpoint =
    tipo === 'destino'
      ? `/programacion/rutas/${id}/imagen`
      : `/programacion/buses/${id}/imagen`

  function selectFile(selected: File | undefined) {
    setError('')
    setStatus('')
    setProgress(0)
    if (!selected) {
      setFile(null)
      return
    }
    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp']
    if (!allowedTypes.includes(selected.type)) {
      setFile(null)
      setError('Selecciona una imagen JPG, PNG o WEBP.')
      return
    }
    if (selected.size > 2 * 1024 * 1024) {
      setFile(null)
      setError('La imagen no puede superar los 2 MB.')
      return
    }
    setFile(selected)
  }

  async function upload() {
    if (!file || loading) return
    setLoading(true)
    setError('')
    setStatus('Preparando carga segura…')
    setProgress(0)
    try {
      const signature = await apiRequest<FirmaImagen>(
        '/programacion/imagenes/firma',
        token,
        'POST',
        { tipo },
      )
      if (file.size > signature.max_bytes) {
        throw new Error('La imagen supera el tamaño máximo permitido.')
      }
      setStatus('Subiendo imagen…')
      const uploaded = await subirACloudinary(file, signature, setProgress)
      setStatus('Guardando imagen en ViajaYa…')
      const saved = await apiRequest<ImagenGuardada>(
        endpoint,
        token,
        'PATCH',
        { public_id: uploaded.public_id },
      )
      onSaved(saved)
      setFile(null)
      setProgress(100)
      setStatus('Imagen guardada correctamente.')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'No se pudo guardar la imagen.')
      setStatus('')
    } finally {
      setLoading(false)
    }
  }

  async function remove() {
    if (!imagenPublicId || loading) return
    if (!window.confirm('¿Quieres quitar la imagen asociada?')) return
    setLoading(true)
    setError('')
    setStatus('Quitando imagen…')
    try {
      const saved = await apiRequest<ImagenGuardada>(endpoint, token, 'DELETE')
      onSaved(saved)
      setFile(null)
      setStatus('Imagen retirada correctamente.')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'No se pudo quitar la imagen.')
      setStatus('')
    } finally {
      setLoading(false)
    }
  }

  const source = preview || (!imageFailed ? cloudinaryUrl(imagenUrl, { ancho: 640 }) : null)

  return (
    <section className="subida-imagen" aria-label="Imagen del registro">
      <div className="subida-imagen-heading">
        <div>
          <strong>Imagen {tipo === 'destino' ? 'del destino' : 'del bus'}</strong>
          <p>JPG, PNG o WEBP · máximo 2 MB</p>
        </div>
        <ImagePlus size={20} aria-hidden="true" />
      </div>

      <div
        className={`subida-imagen-preview${dragging ? ' is-dragging' : ''}`}
        onDragOver={(event) => {
          event.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault()
          setDragging(false)
          selectFile(event.dataTransfer.files?.[0])
        }}
      >
        {source ? (
          <img
            src={source}
            alt={alt}
            loading="lazy"
            onError={() => setImageFailed(true)}
          />
        ) : (
          <div className="subida-imagen-placeholder">
            <ImagePlus size={28} aria-hidden="true" />
            <span>Sin imagen disponible</span>
            <small>También puedes arrastrar una imagen aquí</small>
          </div>
        )}
      </div>

      <div className="subida-imagen-controls">
        <label className="subida-imagen-picker">
          <Upload size={16} aria-hidden="true" />
          {file ? 'Cambiar archivo' : 'Seleccionar imagen'}
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            disabled={loading}
            onChange={(event) => {
              selectFile(event.currentTarget.files?.[0])
              event.currentTarget.value = ''
            }}
          />
        </label>

        {file && (
          <button
            type="button"
            className="subida-imagen-primary"
            disabled={loading}
            onClick={() => void upload()}
          >
            {loading ? <LoaderCircle className="subida-imagen-spin" size={16} /> : <Upload size={16} />}
            {loading ? 'Procesando…' : 'Subir imagen'}
          </button>
        )}

        {imagenPublicId && !file && (
          <button
            type="button"
            className="subida-imagen-remove"
            disabled={loading}
            onClick={() => void remove()}
          >
            <Trash2 size={16} />
            Quitar
          </button>
        )}
      </div>

      {file && <p className="subida-imagen-filename">{file.name}</p>}

      {loading && (
        <div
          className="subida-imagen-progress"
          role="progressbar"
          aria-label="Progreso de carga"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress}
        >
          <span style={{ width: `${progress}%` }} />
        </div>
      )}

      {status && <p className="subida-imagen-status" role="status">{status}</p>}
      {error && <p className="subida-imagen-error" role="alert">{error}</p>}
    </section>
  )
}
