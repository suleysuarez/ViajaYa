import { describe, expect, it } from 'vitest'
import type { Cupo } from '../services/api'
import { exhaustedWindow, quotaExhaustedText, quotaText, waitText } from './assistant'

const cupo = (hora: number, dia: number, horaEspera = 0, diaEspera = 0): Cupo => ({
  tipo: 'REGISTRADO',
  modo: 'modelo',
  hora: { usadas: 0, limite: 10, restantes: hora, reinicia_en_segundos: horaEspera },
  dia: { usadas: 0, limite: 30, restantes: dia, reinicia_en_segundos: diaEspera },
})

describe('cupo del asistente', () => {
  it('da formato a la espera', () => {
    expect(waitText(30)).toBe('30 s')
    expect(waitText(61)).toBe('2 min')
    expect(waitText(3600)).toBe('1 h')
    expect(waitText(7500)).toBe('2 h 5 min')
    expect(waitText(-5)).toBe('0 s')
  })

  it('detecta la ventana agotada', () => {
    expect(exhaustedWindow(cupo(3, 10))).toBeNull()
    expect(exhaustedWindow(cupo(0, 10))).toBe('hora')
    expect(exhaustedWindow(cupo(0, 0))).toBe('dia')
    expect(exhaustedWindow(cupo(4, 0))).toBe('dia')
  })

  it('muestra las consultas restantes', () => {
    expect(quotaText(cupo(3, 12))).toBe('Puedes hacer 3 consultas más durante esta hora y 12 consultas más en total hoy.')
    expect(quotaText(cupo(1, 5))).toBe('Puedes hacer 1 consulta más durante esta hora y 5 consultas más en total hoy.')
  })

  it('explica el límite alcanzado con el tiempo del backend', () => {
    expect(quotaExhaustedText(cupo(0, 10, 720))).toMatch(/por hora.*12 min/)
    expect(quotaExhaustedText(cupo(5, 0, 0, 7200))).toMatch(/de hoy.*2 h/)
  })
})
