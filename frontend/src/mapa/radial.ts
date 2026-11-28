// Disposición tipo «mapa mental»: el mes en el centro, los ingresos a la izquierda,
// las alcancías a la derecha y lo que se compró alrededor de cada alcancía.
// El tamaño de cada nodo y el grosor de cada conexión son proporcionales a la plata.
import type { Actor, Tramo } from './tipos'

export const CENTRO = 'Ingresos del mes'

export type TipoNodo = 'centro' | 'ingreso' | 'alcancia' | 'gasto'

export interface NodoRadial {
  id: string
  tipo: TipoNodo
  x: number
  y: number
  radio: number
  centavos: number
  porcentaje: number
  actor: Actor
}

export interface EnlaceRadial {
  tramo: Tramo
  desde: NodoRadial
  hasta: NodoRadial
  grosor: number
}

export interface Radial {
  nodos: NodoRadial[]
  enlaces: EnlaceRadial[]
}

const SIN_USAR = ' · sin usar'
const grados = (g: number) => (g * Math.PI) / 180

export function calcularRadial(tramos: Tramo[], ancho: number, alto: number): Radial {
  const visibles = tramos.filter((t) => !t.destino.endsWith(SIN_USAR))
  if (visibles.length === 0) return { nodos: [], enlaces: [] }

  const cx = ancho / 2
  const cy = alto / 2
  const r1 = Math.min(ancho, alto) * 0.3
  const r2 = r1 + 170
  const total = visibles
    .filter((t) => t.destino === CENTRO)
    .reduce((s, t) => s + t.monto.centavos, 0)
  const maximo = Math.max(total, ...visibles.map((t) => t.monto.centavos))
  const radio = (c: number) => 7 + 38 * Math.sqrt(c / maximo)
  const grosor = (c: number) => Math.max(1.5, 22 * (c / maximo))

  const nodos = new Map<string, NodoRadial>()
  const poner = (
    id: string,
    tipo: TipoNodo,
    ang: number,
    dist: number,
    t: Tramo | null,
    c: number,
  ) => {
    nodos.set(id, {
      id,
      tipo,
      x: cx + dist * Math.cos(grados(ang)),
      y: cy + dist * Math.sin(grados(ang)),
      radio: radio(c),
      centavos: c,
      porcentaje: t?.porcentaje ?? 100,
      actor: t?.actor ?? 'PERSONA',
    })
  }

  poner(CENTRO, 'centro', 0, 0, null, total)

  const ingresos = visibles.filter((t) => t.destino === CENTRO)
  ingresos.forEach((t, i) => {
    const ang = repartirAngulo(i, ingresos.length, 180, 70)
    poner(t.origen, 'ingreso', ang, r1, t, t.monto.centavos)
  })

  const alcancias = visibles.filter((t) => t.origen === CENTRO)
  alcancias.forEach((t, i) => {
    const ang = repartirAngulo(i, alcancias.length, 0, 110)
    poner(t.destino, 'alcancia', ang, r1, t, t.monto.centavos)
  })

  for (const padre of alcancias) {
    const hijos = visibles.filter((t) => t.origen === padre.destino)
    const angPadre = angulo(nodos.get(padre.destino) as NodoRadial, cx, cy)
    hijos.forEach((t, i) => {
      const ang = repartirAngulo(i, hijos.length, angPadre, 22 * hijos.length)
      poner(t.destino, 'gasto', ang, r2, t, t.monto.centavos)
    })
  }

  const enlaces: EnlaceRadial[] = visibles
    .filter((t) => nodos.has(t.origen) && nodos.has(t.destino))
    .map((t) => ({
      tramo: t,
      desde: nodos.get(t.origen) as NodoRadial,
      hasta: nodos.get(t.destino) as NodoRadial,
      grosor: grosor(t.monto.centavos),
    }))

  return { nodos: [...nodos.values()], enlaces }
}

function repartirAngulo(i: number, n: number, centro: number, abanico: number): number {
  if (n <= 1) return centro
  return centro - abanico / 2 + (abanico * i) / (n - 1)
}

function angulo(n: NodoRadial, cx: number, cy: number): number {
  return (Math.atan2(n.y - cy, n.x - cx) * 180) / Math.PI
}

// Conexión curva entre dos nodos (se dobla un poco, como en un grafo).
export function rutaEnlace(e: EnlaceRadial): string {
  const { x: x0, y: y0 } = e.desde
  const { x: x1, y: y1 } = e.hasta
  const mx = (x0 + x1) / 2
  const my = (y0 + y1) / 2
  const dx = x1 - x0
  const dy = y1 - y0
  const curva = 0.12
  return `M${x0},${y0} Q${mx - dy * curva},${my + dx * curva} ${x1},${y1}`
}
