import { describe, expect, it } from 'vitest'
import { MAPA_DEMO } from './datosDemo'
import { calcularLayout, rutaCinta } from './layout'

const MEDIDAS = { ancho: 900, alto: 400, anchoNodo: 12, separacion: 10 }

describe('calcularLayout', () => {
  const layout = calcularLayout(MAPA_DEMO.tramos, MEDIDAS)
  const nodo = (id: string) => layout.nodos.find((n) => n.id === id)!

  it('ordena los nodos en columnas: fuentes, total, alcancías, destinos', () => {
    expect(nodo('PayPal').columna).toBe(0)
    expect(nodo('Ingresos del mes').columna).toBe(1)
    expect(nodo('alquiler').columna).toBe(2)
    expect(nodo('Libre').columna).toBe(2)
    expect(nodo('Cargador 65 W').columna).toBe(3)
  })

  it('la altura de cada nodo es proporcional a la plata que pasa por él', () => {
    const total = nodo('Ingresos del mes')
    const paypal = nodo('PayPal')
    expect(paypal.alto / total.alto).toBeCloseTo(0.4, 5)
  })

  it('no se sale del alto disponible en ninguna columna', () => {
    for (const n of layout.nodos) expect(n.y + n.alto).toBeLessThanOrEqual(MEDIDAS.alto + 1)
  })

  it('las cintas que salen de un nodo ocupan exactamente su alto', () => {
    const salen = layout.cintas.filter((c) => c.tramo.origen === 'Ingresos del mes')
    const suma = salen.reduce((s, c) => s + c.grosor, 0)
    expect(suma).toBeCloseTo(nodo('Ingresos del mes').alto, 5)
  })

  it('cada cinta lleva el actor de su tramo', () => {
    const cargador = layout.cintas.find((c) => c.tramo.destino === 'Cargador 65 W')!
    expect(cargador.actor).toBe('AGENTE_CON_APROBACION')
  })

  it('sin tramos no dibuja nada', () => {
    expect(calcularLayout([], MEDIDAS)).toEqual({ nodos: [], cintas: [] })
  })

  it('la ruta de una cinta es un trazo cerrado', () => {
    expect(rutaCinta(layout.cintas[0])).toMatch(/^M.*Z$/)
  })
})
