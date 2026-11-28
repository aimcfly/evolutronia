import { describe, expect, it } from 'vitest'
import { MAPA_DEMO } from './datosDemo'
import { CENTRO, calcularRadial, rutaEnlace } from './radial'

describe('calcularRadial', () => {
  const r = calcularRadial(MAPA_DEMO.tramos, 900, 600)
  const nodo = (id: string) => r.nodos.find((n) => n.id === id)!

  it('pone el mes en el centro', () => {
    expect(nodo(CENTRO).x).toBe(450)
    expect(nodo(CENTRO).y).toBe(300)
  })

  it('los ingresos van a la izquierda y las alcancías a la derecha', () => {
    expect(nodo('PayPal').x).toBeLessThan(450)
    expect(nodo('alquiler').x).toBeGreaterThan(450)
  })

  it('las compras quedan más lejos del centro que su alcancía', () => {
    const d = (id: string) => Math.hypot(nodo(id).x - 450, nodo(id).y - 300)
    expect(d('Cargador 65 W')).toBeGreaterThan(d('agente:ag-1'))
  })

  it('no dibuja los «sin usar» como nodos', () => {
    expect(r.nodos.some((n) => n.id.endsWith('sin usar'))).toBe(false)
  })

  it('un nodo con más plata es más grande', () => {
    expect(nodo('PayPal').radio).toBeGreaterThan(nodo('Wise').radio)
    expect(nodo(CENTRO).radio).toBeGreaterThan(nodo('PayPal').radio)
  })

  it('cada compra conserva quién la movió', () => {
    expect(nodo('Componentes').actor).toBe('AGENTE_AUTORIZACION_PREVIA')
  })

  it('sin tramos no dibuja nada y las rutas son curvas', () => {
    expect(calcularRadial([], 900, 600)).toEqual({ nodos: [], enlaces: [] })
    expect(rutaEnlace(r.enlaces[0])).toMatch(/^M.* Q/)
  })
})
