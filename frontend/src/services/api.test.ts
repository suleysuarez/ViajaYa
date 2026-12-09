// Modificado por: Suley.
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

describe('Errores con el formato del backend y fallos de red', () => {
  it('lee el 422 propio del backend ({ codigo, mensaje, detalle }) y traduce el mensaje', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      new Response(JSON.stringify({
        codigo: 'PeticionInvalida',
        mensaje: 'Revisa los datos enviados.',
        detalle: [
          { campo: ['body', 'telefono'], mensaje: 'String should have at most 15 characters' },
          { campo: ['body', 'tipo_documento'], mensaje: "Input should be 'CC', 'TI', 'CE' or 'PA'" },
        ],
      }), { status: 422 }),
    ))

    const { apiRequest } = await import('./api')

    await expect(apiRequest('/acceso/me', undefined, 'PATCH', {})).rejects.toMatchObject({
      status: 422,
      code: 'PeticionInvalida',
      message: 'Revisa los datos enviados.',
      fieldErrors: {
        telefono: 'Máximo 15 caracteres.',
        tipo_documento: 'El valor no es válido.',
      },
    })
  })

  describe('Transmisión del asistente', () => {
    it('procesa el evento final del contrato SSE y envía el token', async () => {
      vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')
      const fetchMock = vi.fn().mockResolvedValue(new Response(
        'event: fin\ndata: {"texto":"Listo","origen":"reglas","modelo":null,"cupo":null}\n\n',
        { headers: { 'Content-Type': 'text/event-stream' } },
      ))
      vi.stubGlobal('fetch', fetchMock)
      const { asistenteApi } = await import('./api')
      const onEvento = vi.fn()

      await asistenteApi.enviar('Precio a Bucaramanga', async () => 'jwt', null, onEvento)

      expect(fetchMock).toHaveBeenCalledWith(
        'https://api.example.test/asistente/chat',
        expect.objectContaining({
          headers: { 'Content-Type': 'application/json', Authorization: 'Bearer jwt' },
        }),
      )
      expect(onEvento).toHaveBeenCalledWith(expect.objectContaining({
        tipo: 'fin',
        texto: 'Listo',
        origen: 'reglas',
      }))
    })

    it('toma el tipo del nombre del evento cuando data no lo incluye', async () => {
      vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(
        'event: error\ndata: {"codigo":"ProveedorNoDisponible","mensaje":"Sin cupo"}\n\n',
        { headers: { 'Content-Type': 'text/event-stream' } },
      )))
      const { asistenteApi } = await import('./api')
      const onEvento = vi.fn()

      await asistenteApi.enviar('Precio a Bucaramanga', undefined, null, onEvento)

      expect(onEvento).toHaveBeenCalledWith({
        tipo: 'error',
        codigo: 'ProveedorNoDisponible',
        mensaje: 'Sin cupo',
      })
    })

    it('no acepta una transmisión que termina sin evento fin o error', async () => {
      vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(
        'event: token\ndata: {"tipo":"token","texto":"incompleto"}\n\n',
        { headers: { 'Content-Type': 'text/event-stream' } },
      )))
      const { asistenteApi } = await import('./api')

      await expect(
        asistenteApi.enviar('Precio a Bucaramanga', undefined, null, vi.fn()),
      ).rejects.toThrow('La conexión terminó antes de completar la respuesta del asistente.')
    })

    it('expone el tiempo indicado por el servidor para el error 429', async () => {
      vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')
      vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(
        JSON.stringify({ detail: { codigo: 'LIMITE', mensaje: 'Alcanzaste el límite.' } }),
        { status: 429, headers: { 'Retry-After': '120' } },
      )))
      const { asistenteApi } = await import('./api')

      await expect(
        asistenteApi.enviar('Precio a Bucaramanga', undefined, null, vi.fn()),
      ).rejects.toThrow('Alcanzaste el límite. Intenta en 2 min.')
    })
  })

  it('conserva el código del backend en un 409', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      new Response(JSON.stringify({
        codigo: 'SillaOcupada',
        mensaje: 'La operación entra en conflicto con otro registro.',
        detalle: null,
      }), { status: 409 }),
    ))

    const { apiRequest } = await import('./api')

    await expect(apiRequest('/venta/compras', undefined, 'POST', {})).rejects.toMatchObject({
      status: 409,
      code: 'SillaOcupada',
    })
  })

  it('si no hay conexión devuelve un error en español con estado 0', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    const { apiRequest } = await import('./api')

    await expect(apiRequest('/acceso/me')).rejects.toMatchObject({
      status: 0,
      message: 'No se pudo conectar con el servidor. Revisa tu conexión e intenta de nuevo.',
    })
  })

  it('las consultas públicas (sillas) también avisan en español si no hay conexión', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    const { travelApi } = await import('./api')

    await expect(travelApi.seats('1')).rejects.toMatchObject({ status: 0 })
  })

  it('una consulta cancelada (AbortError) no se confunde con un fallo de red', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test')
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new DOMException('abortado', 'AbortError')))

    const { travelApi } = await import('./api')

    await expect(travelApi.cities(new AbortController().signal)).rejects.toMatchObject({
      name: 'AbortError',
    })
  })
})