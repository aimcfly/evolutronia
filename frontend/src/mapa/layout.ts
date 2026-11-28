// Calcula la geometría de un diagrama de flujo (Sankey) sin librerías.
// Entrada: los tramos del back. Salida: nodos en columnas y cintas entre ellos.
import type { Actor, Tramo } from './tipos'

export interface NodoLayout {
  id: string
  columna: number
  x: number
  y: number
  alto: number
  centavos: number
}

export interface CintaLayout {
  tramo: Tramo
  x0: number
  y0: number
  x1: number
  y1: number
  grosor: number
  actor: Actor
}

export interface Layout {
  nodos: NodoLayout[]
  cintas: CintaLayout[]
}

export interface Medidas {
  ancho: number
  alto: number
  anchoNodo: number
  separacion: number
}

export function calcularLayout(tramos: Tramo[], m: Medidas): Layout {
  if (tramos.length === 0) return { nodos: [], cintas: [] }

  const ids: string[] = []
  const entra = new Map<string, number>()
  const sale = new Map<string, number>()
  for (const t of tramos) {
    for (const id of [t.origen, t.destino]) if (!ids.includes(id)) ids.push(id)
    sale.set(t.origen, (sale.get(t.origen) ?? 0) + t.monto.centavos)
    entra.set(t.destino, (entra.get(t.destino) ?? 0) + t.monto.centavos)
  }

  // Columna = camino más largo desde una fuente (los datos no tienen ciclos).
  const columna = new Map<string, number>()
  const nivel = (id: string, visitados: Set<string>): number => {
    const conocido = columna.get(id)
    if (conocido !== undefined) return conocido
    if (visitados.has(id)) throw new Error(`Ciclo en el mapa en «${id}»`)
    visitados.add(id)
    const origenes = tramos.filter((t) => t.destino === id).map((t) => t.origen)
    const n = origenes.length === 0 ? 0 : Math.max(...origenes.map((o) => nivel(o, visitados))) + 1
    columna.set(id, n)
    return n
  }
  for (const id of ids) nivel(id, new Set())

  const columnas = Math.max(...columna.values()) + 1
  const valor = (id: string) => Math.max(entra.get(id) ?? 0, sale.get(id) ?? 0)
  const porColumna: string[][] = Array.from({ length: columnas }, () => [])
  for (const id of ids) porColumna[columna.get(id) ?? 0].push(id)

  // Una sola escala para todo el diagrama: la de la columna más apretada.
  const escala = Math.min(
    ...porColumna.map((col) => {
      const total = col.reduce((s, id) => s + valor(id), 0)
      return total === 0 ? Infinity : (m.alto - m.separacion * (col.length - 1)) / total
    }),
  )

  const paso = columnas > 1 ? (m.ancho - m.anchoNodo) / (columnas - 1) : 0
  const nodos = new Map<string, NodoLayout>()
  porColumna.forEach((col, c) => {
    // Desde la segunda columna, cada nodo se ordena por la altura media de sus orígenes
    // (así las cintas casi no se cruzan).
    if (c > 0) {
      const centro = (id: string) => {
        const ys = tramos
          .filter((t) => t.destino === id)
          .map((t) => nodos.get(t.origen))
          .filter((n): n is NodoLayout => n !== undefined)
          .map((n) => n.y + n.alto / 2)
        return ys.length ? ys.reduce((s, y) => s + y, 0) / ys.length : 0
      }
      col.sort((x, y) => centro(x) - centro(y))
    }
    let y = 0
    for (const id of col) {
      const alto = Math.max(1, valor(id) * escala)
      nodos.set(id, { id, columna: c, x: c * paso, y, alto, centavos: valor(id) })
      y += alto + m.separacion
    }
  })

  // Cada cinta sale apilada debajo de la anterior en su origen y entra igual en su destino.
  const usadoSalida = new Map<string, number>()
  const usadoEntrada = new Map<string, number>()
  // Las cintas se apilan en el orden vertical de su otro extremo.
  const yDe = (id: string) => nodos.get(id)?.y ?? 0
  const ordenSalida = [...tramos].sort((x, y) => yDe(x.destino) - yDe(y.destino))
  const ordenEntrada = [...tramos].sort((x, y) => yDe(x.origen) - yDe(y.origen))
  const posSalida = new Map<Tramo, number>()
  const posEntrada = new Map<Tramo, number>()
  for (const t of ordenSalida) {
    const usado = usadoSalida.get(t.origen) ?? 0
    posSalida.set(t, usado)
    usadoSalida.set(t.origen, usado + Math.max(1, t.monto.centavos * escala))
  }
  for (const t of ordenEntrada) {
    const usado = usadoEntrada.get(t.destino) ?? 0
    posEntrada.set(t, usado)
    usadoEntrada.set(t.destino, usado + Math.max(1, t.monto.centavos * escala))
  }
  const cintas: CintaLayout[] = tramos.map((tramo) => {
    const o = nodos.get(tramo.origen) as NodoLayout
    const d = nodos.get(tramo.destino) as NodoLayout
    const grosor = Math.max(1, tramo.monto.centavos * escala)
    const ys = posSalida.get(tramo) ?? 0
    const ye = posEntrada.get(tramo) ?? 0
    return {
      tramo,
      x0: o.x + m.anchoNodo,
      y0: o.y + ys,
      x1: d.x,
      y1: d.y + ye,
      grosor,
      actor: tramo.actor,
    }
  })

  return { nodos: [...nodos.values()], cintas }
}

// Cinta con bordes curvos entre dos nodos.
export function rutaCinta(c: CintaLayout): string {
  const xm = (c.x0 + c.x1) / 2
  const a = c.y0
  const b = c.y1
  return [
    `M${c.x0},${a}`,
    `C${xm},${a} ${xm},${b} ${c.x1},${b}`,
    `L${c.x1},${b + c.grosor}`,
    `C${xm},${b + c.grosor} ${xm},${a + c.grosor} ${c.x0},${a + c.grosor}`,
    'Z',
  ].join(' ')
}
