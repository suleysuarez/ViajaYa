// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { Gestion } from './Gestion'

const mocks = vi.hoisted(() => ({
  apiRequest: vi.fn(),
}))

vi.mock('../services/api', async (importOriginal) => ({
  ...await importOriginal<typeof import('../services/api')>(),
  apiRequest: mocks.apiRequest,
}))

const token = async () => 'token-prueba'

const indicatorsFixture = {
  ventas_brutas: '160000.00',
  ingresos_netos: '150000.00',
  reembolsos: '10000.00',
  vendidos: 5,
  cancelaciones: 1,
  ocupacion_porcentaje: '50.00',
  tiquetes_vendidos: 6,
  capacidad_total: 80,
  asientos_ocupados: 40,
  ocupacion_por_viaje: [
    { id_viaje: 1, capacidad: 40, ocupadas: 30, proximo: true },
    { id_viaje: 2, capacidad: 40, ocupadas: 10, proximo: false },
  ],
  viajes_proximos: 2,
  baja_ocupacion: 0,
  porcentaje_cancelaciones: '20.00',
  ingreso_promedio_por_viaje: '75000.00',
  demanda_por_ruta: [],
  pareto_rutas: [
    {
      origen: 'Pamplona',
      destino: 'Cucuta',
      vendidos: 2,
      acumulado: '100.00',
    },
  ],
  compras_creadas: 7,
  compras_pagadas: 3,
  conversion_compras: '42.86',
  embudo_pagos: [
    { etapa: 'Compras creadas', cantidad: 7 },
    { etapa: 'Con intento de pago', cantidad: 5 },
    { etapa: 'Compras pagadas', cantidad: 3 },
  ],
  distribucion_reembolsos: [
    { tramo: '90%', cantidad: 2 },
    { tramo: '50%', cantidad: 1 },
    { tramo: '0%', cantidad: 0 },
  ],
  demanda_horaria: [
    { dia: 1, hora: 8, vendidos: 2 },
    { dia: 3, hora: 14, vendidos: 3 },
  ],
  desglose_temporal: [],
  calidad_datos: {
    D1: 0,
    D2: 0,
    D3: 0,
    D4: 0,
    D5: 0,
    D6: 0,
  },
  alertas: [],
}


beforeEach(() => {
  mocks.apiRequest.mockReset()
})

afterEach(() => {
  cleanup()
})

describe('Panel administrativo', () => {
  it('carga los indicadores del administrador', async () => {
    mocks.apiRequest.mockResolvedValue(indicatorsFixture)

    render(<Gestion token={token} />)

    expect(
      screen.getByText('Centro de operaciones')
    ).toBeInTheDocument()

    expect(mocks.apiRequest).toHaveBeenCalledWith(
      expect.stringContaining('/venta/admin/indicadores'),
      token
    )

    expect(await screen.findByText('Ingresos netos')).toBeInTheDocument()
    expect(screen.getByText('Ventas brutas')).toBeInTheDocument()
  })

  it('permite navegar hacia la gestión de rutas', async () => {
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/admin/indicadores?')) {
        return indicatorsFixture
      }

      if (path.startsWith('/programacion/admin/listados/rutas?')) {
        return { registros: [{
          id_ruta: 1,
          origen: 'Pamplona',
          destino: 'Cúcuta',
          distancia_km: 75,
          duracion_estimada_min: 120,
          precio_base: 25000,
          estado: 'ACTIVA',
        }],
          total: 1,
          estados: ['ACTIVA'],
          page: 1,
          size: 20,
          total_paginas: 1,
        }
      }

      return []
    })

    render(<Gestion token={token} />)

    fireEvent.click(
      screen.getByRole('button', { name: /^Rutas$/i })
    )

    expect(
      await screen.findByRole('cell', { name: 'Pamplona' })
    ).toBeInTheDocument()

    expect(
      screen.getByRole('cell', { name: 'Cúcuta' })
    ).toBeInTheDocument()

    expect(mocks.apiRequest).toHaveBeenCalledWith(
      expect.stringContaining('/programacion/admin/listados/rutas?'),
      token
    )
  })

  it('consulta indicadores con la agrupacion seleccionada', async () => {
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/admin/indicadores?')) {
        return indicatorsFixture
      }

      return []
    })

    render(<Gestion token={token} />)

    await screen.findByText('Ingresos netos')

    fireEvent.change(screen.getByLabelText('Agrupar por'), {
      target: { value: 'semana' },
    })

    fireEvent.click(screen.getByRole('button', {
      name: /Aplicar filtros/i,
    }))

    await waitFor(() => {
      expect(mocks.apiRequest).toHaveBeenCalledWith(
        expect.stringContaining('agrupacion=semana'),
        token,
      )
    })
  })

  it('maneja errores de conexión con el servidor', async () => {
    mocks.apiRequest.mockRejectedValue(
      new Error('Servidor no disponible')
    )

    render(<Gestion token={token} />)

    const errors = await screen.findAllByText(
      'Servidor no disponible'
    )

    expect(errors.length).toBeGreaterThan(0)
  })
})


describe('A5 - Desactivacion administrativa', () => {
  beforeEach(() => {
    Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
      configurable: true,
      writable: true,
      value: function (this: HTMLDialogElement) {
        this.setAttribute('open', '')
      },
    })

    Object.defineProperty(HTMLDialogElement.prototype, 'close', {
      configurable: true,
      writable: true,
      value: function (this: HTMLDialogElement) {
        this.removeAttribute('open')
      },
    })
  })

  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  async function openRetirement(
    resource: 'buses' | 'rutas',
    impact = { viajes: 0, tiquetes: 0, bloqueado: false },
    fail = false,
  ) {
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/admin/indicadores?')) {
        return indicatorsFixture
      }

      if (path.includes('/impacto-retiro/')) {
        if (fail) throw new Error('Impact unavailable')
        return impact
      }

      if (path.includes('/listados/' + resource + '?')) {
        const row = resource === 'buses'
          ? {
              id_bus: 1,
              placa: 'ABC123',
              modelo: 'Bus de prueba',
              capacidad: 40,
              estado: 'DISPONIBLE',
            }
          : {
              id_ruta: 1,
              origen: 'Pamplona',
              destino: 'Cucuta',
              distancia_km: 75,
              duracion_estimada_min: 120,
              precio_base: 25000,
              estado: 'ACTIVA',
            }

        return {
          registros: [row],
          total: 1,
          estados: [row.estado],
          page: 1,
          size: 20,
          total_paginas: 1,
        }
      }

      return []
    })

    render(<Gestion token={token} />)

    fireEvent.click(screen.getByRole('button', {
      name: new RegExp('^' + resource + '$', 'i'),
    }))

    fireEvent.click(await screen.findByRole('button', {
      name: 'Desactivar',
    }))

    if (fail) {
      await screen.findByText(/No se pudo consultar el impacto/)
    } else {
      await screen.findByText('Viajes afectados:')
    }
    return screen.getByRole('dialog')
  }

  it('muestra la advertencia antes de desactivar un bus', async () => {
    const dialog = await openRetirement('buses')

    expect(within(dialog).getByText('ABC123')).toBeInTheDocument()

    expect(within(dialog).getByText(
      /viajes programados y tiquetes vendidos/
    )).toBeInTheDocument()

    expect(mocks.apiRequest.mock.calls.some(
      (call) => call[2] === 'DELETE'
    )).toBe(false)
  })

  it.each(['buses', 'rutas'] as const)(
    'blocks retirement with associated tickets: %s',
    async (resource) => {
      const dialog = await openRetirement(resource, {
        viajes: 2,
        tiquetes: 5,
        bloqueado: true,
      })

      expect(within(dialog).getByText('Viajes afectados:'))
        .toHaveTextContent('Viajes afectados: 2')

      expect(within(dialog).getByText('Tiquetes asociados:'))
        .toHaveTextContent('Tiquetes asociados: 5')

      expect(within(dialog).queryByRole('button', {
        name: /Confirmar desactivaci.n/i,
      })).not.toBeInTheDocument()

      expect(mocks.apiRequest.mock.calls.some(
        (call) => call[2] === 'DELETE'
      )).toBe(false)
    },
  )

  it('prevents retirement when impact query fails', async () => {
    const dialog = await openRetirement(
      'buses',
      { viajes: 0, tiquetes: 0, bloqueado: false },
      true,
    )

    expect(within(dialog).getByRole('button', {
      name: /Confirmar desactivaci.n/i,
    })).toBeDisabled()

    expect(mocks.apiRequest.mock.calls.some(
      (call) => call[2] === 'DELETE'
    )).toBe(false)
  })

  it('permite cancelar sin modificar el registro', async () => {
    const dialog = await openRetirement('buses')

    fireEvent.click(within(dialog).getByRole('button', {
      name: 'Cancelar',
    }))

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()

    expect(mocks.apiRequest.mock.calls.some(
      (call) => call[2] === 'DELETE'
    )).toBe(false)
  })

  it('envia la solicitud al confirmar una ruta', async () => {
    const dialog = await openRetirement('rutas')

    fireEvent.click(within(dialog).getByRole('button', {
      name: /Confirmar desactivaci.n/i,
    }))

    await waitFor(() => {
      expect(mocks.apiRequest).toHaveBeenCalledWith(
        '/programacion/rutas/1',
        token,
        'DELETE',
      )
    })

    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    })
  })

  it('muestra el bloqueo cuando existen ventas asociadas', async () => {
    const { ApiError } = await import('../services/api')
    const dialog = await openRetirement('buses')

    mocks.apiRequest.mockRejectedValueOnce(
      new ApiError('El bus tiene viajes con tiquetes vendidos.', 409)
    )

    fireEvent.click(within(dialog).getByRole('button', {
      name: /Confirmar desactivaci.n/i,
    }))

    expect(await screen.findByRole('heading', {
      name: /Operaci.n bloqueada/,
    })).toBeInTheDocument()

    expect(within(dialog).getByText(
      'El bus tiene viajes con tiquetes vendidos.'
    )).toBeInTheDocument()

    expect(within(dialog).getByRole('button', {
      name: /Ver programaci.n/i,
    })).toBeInTheDocument()

    expect(within(dialog).queryByRole('button', {
      name: /Confirmar desactivaci.n/i,
    })).not.toBeInTheDocument()
  })

  it('evita solicitudes duplicadas mientras se procesa', async () => {
    const dialog = await openRetirement('buses')

    let finish = () => {}

    mocks.apiRequest.mockImplementationOnce(
      () => new Promise<void>((resolve) => {
        finish = resolve
      })
    )

    const button = within(dialog).getByRole('button', {
      name: /Confirmar desactivaci.n/i,
    })

    fireEvent.click(button)
    expect(button).toBeDisabled()

    fireEvent.click(button)

    expect(mocks.apiRequest.mock.calls.filter(
      (call) => call[2] === 'DELETE'
    )).toHaveLength(1)

    finish()

    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    })
  })
})


describe('Integracion de endpoints administrativos', () => {
  it.each([
    ['Rutas', '/programacion/admin/listados/rutas?'],
    ['Buses', '/programacion/admin/listados/buses?'],
    ['Conductores', '/programacion/admin/listados/conductores?'],
    ['Programaci\u00f3n', '/programacion/admin/listados/viajes?'],
    ['Despachos', '/programacion/admin/listados/viajes?'],
    ['Compras', '/venta/admin/compras?'],
    ['Pagos', '/venta/admin/pagos?'],
    ['Tiquetes', '/venta/admin/tiquetes?'],
    ['Cancelaciones', '/venta/admin/cancelaciones?'],
  ])('conecta el modulo %s con su endpoint', async (tab, endpoint) => {
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/admin/indicadores?')) {
        return indicatorsFixture
      }

      if (path.startsWith('/programacion/admin/listados/')) {
        return {
          registros: [],
          total: 0,
          estados: [],
          page: 1,
          size: 20,
          total_paginas: 1,
        }
      }

      return []
    })

    render(<Gestion token={token} />)

    fireEvent.click(screen.getByRole('button', {
      name: new RegExp('^' + tab + '$', 'i'),
    }))

    await waitFor(() => {
      expect(mocks.apiRequest).toHaveBeenCalledWith(
        expect.stringContaining(endpoint),
        token
      )
    })
  })
})

describe('Navegacion del modulo de reportes', () => {
  it('muestra Reportes en el menu y abre su panel', async () => {
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/admin/indicadores?')) return indicatorsFixture
      if (path.startsWith('/programacion/admin/')) return []
      return []
    })

    render(<Gestion token={token} />)

    fireEvent.click(screen.getByRole('button', { name: /^Reportes$/i }))

    expect(await screen.findByLabelText('Reportes administrativos')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Configurar informe' })).toBeInTheDocument()
  })
})

describe('Tablero de despachos', () => {
  it('resume el dia seleccionado y permite registrar la salida de un viaje', async () => {
    const now = new Date()
    const today = [
      now.getFullYear(),
      String(now.getMonth() + 1).padStart(2, '0'),
      String(now.getDate()).padStart(2, '0'),
    ].join('-')
    const trips = [
      {
        id_viaje: 31,
        fecha_salida: today,
        hora_salida: '09:30:00',
        fecha_llegada_estimada: `${today}T12:00:00`,
        origen: 'Pamplona',
        destino: 'Cúcuta',
        placa: 'ABC123',
        conductor_nombre: 'Ana Ruiz',
        capacidad: 40,
        ocupadas: 18,
        precio: 25000,
        estado: 'PROGRAMADO',
      },
      {
        id_viaje: 32,
        fecha_salida: today,
        hora_salida: '10:00:00',
        fecha_llegada_estimada: `${today}T12:30:00`,
        origen: 'Pamplona',
        destino: 'Bucaramanga',
        placa: 'XYZ789',
        conductor_nombre: 'Luis Díaz',
        capacidad: 36,
        ocupadas: 21,
        precio: 32000,
        estado: 'EN_CURSO',
      },
      {
        id_viaje: 33,
        fecha_salida: today,
        hora_salida: '07:00:00',
        fecha_llegada_estimada: `${today}T10:00:00`,
        origen: 'Cúcuta',
        destino: 'Pamplona',
        placa: 'JKL456',
        conductor_nombre: 'Marta Gil',
        capacidad: 32,
        ocupadas: 28,
        precio: 20000,
        estado: 'FINALIZADO',
      },
    ]
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/admin/indicadores?')) return indicatorsFixture
      if (path.startsWith('/programacion/admin/listados/viajes?')) {
        return { registros: trips, total: trips.length, estados: [], page: 1, size: 20, total_paginas: 1 }
      }
      if (path === '/programacion/admin/viajes') return trips
      if (path.startsWith('/programacion/admin/')) return []
      return {}
    })

    render(<Gestion token={token} />)
    fireEvent.click(screen.getByRole('button', { name: /^Despachos$/i }))

    expect(await screen.findByText('En ruta ahora')).toBeInTheDocument()
    expect(screen.getByText('Pamplona → Cúcuta')).toBeInTheDocument()
    expect(screen.getByText('Pamplona → Bucaramanga')).toBeInTheDocument()
    expect(screen.getByText('Cúcuta → Pamplona')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Registrar salida' }))
    await waitFor(() => {
      expect(mocks.apiRequest).toHaveBeenCalledWith(
        '/programacion/viajes/31/despacho?estado=EN_CURSO',
        token,
        'PATCH',
        undefined,
      )
    })
  })
})


describe('Cancelacion administrativa de viajes', () => {
  it('muestra el motivo del rechazo junto al viaje afectado', async () => {
    const { ApiError } = await import('../services/api')
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true)
    const mensaje = 'El viaje tiene reservas o ventas vigentes.'

    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/admin/indicadores?')) {
        return indicatorsFixture
      }

      if (path === '/programacion/viajes/2622/cancelar') {
        throw new ApiError(mensaje, 409)
      }

      if (path.includes('/listados/viajes?')) {
        return {
          registros: [{
            id_viaje: 2622,
            origen: 'Pamplona',
            destino: 'Cucuta',
            placa: 'TST901',
            estado: 'PROGRAMADO',
            fecha_salida: '2026-12-08',
            hora_salida: '18:00:00',
            precio: 25000,
          }],
          total: 1,
          estados: ['PROGRAMADO'],
          page: 1,
          size: 20,
          total_paginas: 1,
        }
      }

      return []
    })

    try {
      render(<Gestion token={token} />)

      fireEvent.click(screen.getByRole('button', {
        name: /^Programaci.n$/i,
      }))

      fireEvent.click(await screen.findByRole('button', { name: 'Lista' }))

      const button = await screen.findByRole('button', {
        name: 'Cancelar viaje',
      })

      const row = button.closest('tr')!

      fireEvent.click(button)

      expect(await within(row).findByText(mensaje))
        .toBeInTheDocument()

      expect(within(row).getByText('PROGRAMADO'))
        .toBeInTheDocument()

      expect(mocks.apiRequest).toHaveBeenCalledWith(
        '/programacion/viajes/2622/cancelar',
        token,
        'PATCH',
        undefined,
      )
    } finally {
      confirm.mockRestore()
    }
  })
})

describe('Vistas de programación', () => {
  it('permite cambiar entre calendario y lista de viajes', async () => {
    mocks.apiRequest.mockImplementation(async (path: string) => {
      if (path.startsWith('/venta/admin/indicadores?')) return indicatorsFixture

      if (path.includes('/listados/viajes?')) {
        return {
          registros: [{
            id_viaje: 81,
            origen: 'Pamplona',
            destino: 'Cúcuta',
            id_bus: 3,
            id_conductor: 5,
            placa: 'DEMO00',
            capacidad: 40,
            conductor_nombre: 'Lina Díaz',
            ocupadas: 34,
            estado: 'PROGRAMADO',
            fecha_salida: '2026-12-09',
            hora_salida: '08:00:00',
            fecha_llegada_estimada: '2026-12-09T10:30:00',
            precio: 32000,
          }],
          total: 1,
          estados: ['PROGRAMADO'],
          page: 1,
          size: 100,
          total_paginas: 1,
        }
      }

      return []
    })

    render(<Gestion token={token} />)

    fireEvent.click(screen.getByRole('button', { name: /^Programaci.n$/i }))

    expect(await screen.findByRole('complementary', { name: 'Agenda del día' })).toBeInTheDocument()
    const searchInput = screen.getByRole('searchbox', { name: 'Buscar ruta, bus o conductor' })
    expect(searchInput.parentElement?.tagName).toBe('DIV')
    expect(searchInput.parentElement?.firstElementChild?.tagName.toLowerCase()).toBe('svg')
    expect(within(screen.getByLabelText('Navegación de meses')).getByText(/^[A-ZÁÉÍÓÚ][a-záéíóú]+ \d{4}$/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Lista' }))

    expect(await screen.findByRole('region', { name: 'Listado de viajes' })).toBeInTheDocument()
    expect(screen.getByText('Pamplona → Cúcuta')).toBeInTheDocument()
    expect(screen.getByText('DEMO00')).toBeInTheDocument()
    expect(screen.getByText('34/40')).toBeInTheDocument()
  })
})
