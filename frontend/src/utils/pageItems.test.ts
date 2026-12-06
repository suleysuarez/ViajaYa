import { describe, expect, it } from 'vitest'
import { pageItems } from './pageItems'

describe('pageItems', () => {
  it('muestra todas las páginas cuando son pocas', () => {
    expect(pageItems(1, 1)).toEqual([1])
    expect(pageItems(3, 5)).toEqual([1, 2, 3, 4, 5])
    expect(pageItems(4, 7)).toEqual([1, 2, 3, 4, 5, 6, 7])
  })

  it('resume con puntos suspensivos al inicio, en medio y al final', () => {
    expect(pageItems(1, 12)).toEqual([1, 2, 3, 4, 5, 'ellipsis-end', 12])
    expect(pageItems(6, 12)).toEqual([1, 'ellipsis-start', 5, 6, 7, 'ellipsis-end', 12])
    expect(pageItems(12, 12)).toEqual([1, 'ellipsis-start', 8, 9, 10, 11, 12])
  })

  it('mantiene siempre la misma cantidad de elementos', () => {
    for (let page = 1; page <= 20; page += 1) expect(pageItems(page, 20)).toHaveLength(7)
  })
})