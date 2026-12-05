import { describe, expect, it } from 'vitest'

import { cloudinaryUrl } from './cloudinary'

describe('cloudinaryUrl', () => {
  it('agrega formato automático, calidad y ancho', () => {
    expect(
      cloudinaryUrl(
        'https://res.cloudinary.com/demo/image/upload/v1/ViajaYa/foto.jpg',
        { ancho: 480 },
      ),
    ).toBe(
      'https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,w_480/v1/ViajaYa/foto.jpg',
    )
  })

  it('conserva una URL que no pertenece a Cloudinary', () => {
    expect(cloudinaryUrl('https://example.com/foto.jpg')).toBe(
      'https://example.com/foto.jpg',
    )
  })

  it('devuelve undefined cuando no hay imagen', () => {
    expect(cloudinaryUrl(null)).toBeUndefined()
  })
})
