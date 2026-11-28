import { describe, expect, it } from 'vitest'
import { MAPA_DEMO_COMPLETO } from './datosDemo'
import { CENTRO, calcularConstelacion, resumir, rutaTrazo } from './disposicion'

const LIENZO = { columnasX: [180, 380, 560, 760], arriba: 30, alto: 500 }

describe('calcularConstelacion', () => {
  const c = calcularConstelacion(MAPA_DEMO_COMPLETO.tramos, LIENZO)
  const e = (id: string) => c.estrellas.find((x) => x.id === id)!

  it('alinea cada tipo de nodo en su columna', () => {
    expect(e('PayPal').x).toBe(180)
    expect(e(CENTRO).x).toBe(380)
    expect(e('alquiler').x).toBe(560)
    expect(e('Cargador 65 W').x).toBe(760)
  })

  it('el mes va centrado en la altura', () => {
    expect(e(CENTRO).y).toBe(280)
  })

  it('no dibuja lo «sin usar»', () => {
    expect(c.estrellas.some((x) => x.id.endsWith('sin usar'))).toBe(false)
  })

  it('las compras se agrupan junto a su alcancía', () => {
    const luz = e('Luz y agua').y
    const compras = ['Cargador 65 W', 'Componentes'].map((id) => e(id).y)
    expect(compras.every((y) => y !== luz)).toBe(true)
    expect(Math.min(...compras)).toBeGreaterThan(luz)
  })

  it('más plata, punto más grande', () => {
    expect(e(CENTRO).radio).toBeGreaterThan(e('PayPal').radio)
    expect(e('PayPal').radio).toBeGreaterThan(e('Componentes').radio)
  })

  it('cada trazo es una curva horizontal', () => {
    expect(rutaTrazo(c.trazos[0])).toMatch(/^M.* C/)
  })

  it('sin tramos, nada', () => {
    expect(calcularConstelacion([], LIENZO)).toEqual({ estrellas: [], trazos: [] })
  })
})

describe('resumir', () => {
  it('cuenta las compras del agente y el cupo usado', () => {
    const r = resumir(MAPA_DEMO_COMPLETO.tramos)
    expect(r.compras).toBe(5)
    expect(r.aprobadas).toBe(3)
    expect(r.previas).toBe(2)
    expect(r.cupoUsadoPct).toBe(70)
    expect(r.cupoQueda).toBe(5_405)
    expect(r.apartado).toBe(107_000)
  })
})
