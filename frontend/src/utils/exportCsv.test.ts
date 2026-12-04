import { describe, expect, it } from 'vitest'
import { createCsv } from './exportCsv'

describe('A1 - Exportacion CSV', () => {
  it('exporta encabezados y registros', () => {
    const csv = createCsv(
      ['Origen', 'Destino', 'Tiquetes'],
      [['Pamplona', 'Cucuta', 5]],
    )

    expect(csv).toBe(
      '\uFEFF"Origen";"Destino";"Tiquetes"\r\n"Pamplona";"Cucuta";"5"',
    )
  })

  it('incluye BOM para compatibilidad UTF-8', () => {
    expect(createCsv(['Ruta'], []).charCodeAt(0)).toBe(0xFEFF)
  })

  it('escapa correctamente las comillas', () => {
    const csv = createCsv(['Ruta'], [['Ruta "Especial"']])
    expect(csv).toContain('"Ruta ""Especial"""')
  })

  it('conserva los separadores dentro de una celda', () => {
    const csv = createCsv(['Ruta'], [['Pamplona;Cucuta']])
    expect(csv).toContain('"Pamplona;Cucuta"')
  })

  it('maneja valores nulos sin inventar datos', () => {
    const csv = createCsv(['A', 'B'], [[null, undefined]])
    expect(csv).toBe('\uFEFF"A";"B"\r\n"";""')
  })

  it.each(['=1+1', '+1+1', '-1+1', '@SUM(A1)', '  =1+1'])(
    'protege contra formulas: %s',
    value => {
      expect(createCsv(['Dato'], [[value]]))
        .toContain('"' + "'" + value + '"')
    },
  )

  it('conserva los valores numericos negativos', () => {
    expect(createCsv(['Valor'], [[-100]]))
      .toContain('"-100"')
  })
})
