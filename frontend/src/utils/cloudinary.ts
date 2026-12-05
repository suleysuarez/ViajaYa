/**
 * Construye una URL de entrega optimizada para una imagen alojada en Cloudinary.
 * Conserva URLs ajenas a Cloudinary sin modificarlas.
 */
export function cloudinaryUrl(
  url: string | null | undefined,
  options: { ancho?: number } = {},
): string | undefined {
  if (!url) return undefined

  const marker = '/image/upload/'
  const position = url.indexOf(marker)
  if (position < 0) return url

  const ancho = options.ancho
    ? Math.max(1, Math.round(options.ancho))
    : undefined
  const transforms = ['f_auto', 'q_auto']
  if (ancho) transforms.push(`w_${ancho}`)

  const insertionPoint = position + marker.length
  return (
    url.slice(0, insertionPoint) +
    transforms.join(',') +
    '/' +
    url.slice(insertionPoint)
  )
}
