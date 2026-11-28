// Disposición de la «Constelación»: nodos en columnas alineadas.
// Columna 0: de dónde entró. 1: el mes. 2: alcancías y libre. 3: en qué se gastó.
// El tamaño del nodo es la plata; el orden vertical sigue al padre para que las líneas no se crucen.
import type { Actor, Tramo } from './tipos'

export interface Estrella {
  id: string
  columna: number
  x: number
  y: number
  radio: number
  centavos: number
  porcentaje: number
  actor: Actor
}

export interface Trazo {
  tramo: Tramo
  desde: Estrella
  hasta: Estrella
}

export interface Constelacion {
  estrellas: Estrella[]
  trazos: Trazo[]
}

export interface Lienzo {
  columnasX: number[]
  arriba: number
  alto: number
}

const SIN_USAR = ' · sin usar'
export const CENTRO = 'Ingresos del mes'

export function calcularConstelacion(tramos: Tramo[], lienzo: Lienzo): Constelacion {
  const visibles = tramos.filter((t) => !t.destino.endsWith(SIN_USAR))
  if (visibles.length === 0) return { estrellas: [], trazos: [] }

  const columna = new Map<string, number>([[CENTRO, 1]])
  for (const t of visibles) {
    if (t.destino === CENTRO) columna.set(t.origen, 0)
    if (t.origen === CENTRO) columna.set(t.destino, 2)
  }
  for (const t of visibles) {
    if ((columna.get(t.origen) ?? -1) === 2) columna.set(t.destino, 3)
  }

  const valor = new Map<string, number>()
  const tramoDe = new Map<string, Tramo>()
  for (const t of visibles) {
    valor.set(t.destino, (valor.get(t.destino) ?? 0) + t.monto.centavos)
    tramoDe.set(t.destino, t)
    if (columna.get(t.origen) === 0) valor.set(t.origen, t.monto.centavos)
    if (columna.get(t.origen) === 0) tramoDe.set(t.origen, t)
  }
  const maximo = Math.max(...valor.values())
  const radio = (c: number) => 5 + 21 * Math.sqrt(c / maximo)

  const estrellas = new Map<string, Estrella>()
  for (let c = 0; c <= 3; c++) {
    const ids = [...columna.entries()].filter(([, col]) => col === c).map(([id]) => id)
    const n = ids.length
    const ys = ids.map((_, i) =>
      c === 1 ? lienzo.arriba + lienzo.alto / 2 : lienzo.arriba + (lienzo.alto * (i + 0.5)) / n,
    )
    if (c === 3) {
      // Los gastos se agrupan junto a su alcancía: arrancan a su altura y se separan lo justo.
      const padre = (id: string) => estrellas.get(tramoDe.get(id)?.origen ?? '')?.y ?? 0
      ids.sort((a, b) => padre(a) - padre(b))
      const paso = Math.min(lienzo.alto / Math.max(n, 1), 58)
      const grupos = new Map<number, number>()
      for (const id of ids) grupos.set(padre(id), (grupos.get(padre(id)) ?? 0) + 1)
      const vistos = new Map<number, number>()
      ids.forEach((id, i) => {
        const p = padre(id)
        const k = vistos.get(p) ?? 0
        vistos.set(p, k + 1)
        ys[i] = p + (k - ((grupos.get(p) ?? 1) - 1) / 2) * paso
      })
      for (let i = 1; i < n; i++) ys[i] = Math.max(ys[i], ys[i - 1] + paso)
      const exceso = ys[n - 1] - (lienzo.arriba + lienzo.alto - paso / 2)
      if (exceso > 0) for (let i = 0; i < n; i++) ys[i] -= exceso
      for (let i = 0; i < n; i++) ys[i] = Math.max(ys[i], lienzo.arriba + paso / 2 + i * paso)
    }
    ids.forEach((id, i) => {
      const y = ys[i]
      const t = tramoDe.get(id)
      estrellas.set(id, {
        id,
        columna: c,
        x: lienzo.columnasX[c],
        y,
        radio: radio(valor.get(id) ?? 0),
        centavos: valor.get(id) ?? 0,
        porcentaje: id === CENTRO ? 100 : (t?.porcentaje ?? 0),
        actor: id === CENTRO ? 'PERSONA' : (t?.actor ?? 'PERSONA'),
      })
    })
  }

  const trazos = visibles
    .filter((t) => estrellas.has(t.origen) && estrellas.has(t.destino))
    .map((t) => ({
      tramo: t,
      desde: estrellas.get(t.origen) as Estrella,
      hasta: estrellas.get(t.destino) as Estrella,
    }))

  return { estrellas: [...estrellas.values()], trazos }
}

// Línea suave y horizontal entre dos columnas.
export function rutaTrazo(t: Trazo): string {
  const { x: x0, y: y0, radio: r0 } = t.desde
  const { x: x1, y: y1, radio: r1 } = t.hasta
  const a = x0 + r0
  const b = x1 - r1
  const m = (a + b) / 2
  return `M${a},${y0} C${m},${y0} ${m},${y1} ${b},${y1}`
}

export interface Resumen {
  compras: number
  aprobadas: number
  previas: number
  cupoUsadoPct: number
  cupoQueda: number
  apartado: number
}

// Cifras para el panel «Lo que hizo tu agente».
export function resumir(tramos: Tramo[]): Resumen {
  const compras = tramos.filter(
    (t) => t.actor === 'AGENTE_CON_APROBACION' || t.actor === 'AGENTE_AUTORIZACION_PREVIA',
  )
  const cupo = tramos
    .filter((t) => t.origen === CENTRO && t.destino.startsWith('agente:'))
    .reduce((s, t) => s + t.monto.centavos, 0)
  const gastado = compras.reduce((s, t) => s + t.monto.centavos, 0)
  const apartado = tramos
    .filter((t) => t.origen === CENTRO && t.actor === 'REPARTO' && !t.destino.startsWith('agente:'))
    .reduce((s, t) => s + t.monto.centavos, 0)
  return {
    compras: compras.length,
    aprobadas: compras.filter((t) => t.actor === 'AGENTE_CON_APROBACION').length,
    previas: compras.filter((t) => t.actor === 'AGENTE_AUTORIZACION_PREVIA').length,
    cupoUsadoPct: cupo ? Math.round((gastado * 100) / cupo) : 0,
    cupoQueda: cupo - gastado,
    apartado,
  }
}
