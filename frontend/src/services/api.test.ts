import { afterEach, describe, expect, it, vi } from 'vitest'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
  vi.resetModules()
})

describe('Errores de validacion HTTP', () => {
  it('interpreta errores 422 por campo', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      new Response(JSON.stringify({
        detail: [
          {
            loc: ['body', 'placa'],
            msg: 'Placa incorrecta',
          },
        ],
      }), { status: 422 }),
    ))

    const { apiRequest } = await import('./api')

    await expect(apiRequest('/programacion/buses'))
      .rejects.toMatchObject({
        status: 422,
        fieldErrors: {
          placa: 'Placa incorrecta',
        },
      })
  })

  it('conserva los mensajes de conflicto 409', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      new Response(JSON.stringify({
        detail: 'El registro ya existe.',
      }), { status: 409 }),
    ))

    const { apiRequest } = await import('./api')

    await expect(apiRequest('/programacion/buses'))
      .rejects.toMatchObject({
        status: 409,
        message: 'El registro ya existe.',
      })
  })
})
