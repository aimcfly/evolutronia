// Datos de ejemplo con la forma del back (mismos números del boceto).
// Sirven para ver la pantalla sin backend y para las pruebas.
import type { Actor, MapaPlata, Tramo } from './tipos'

const t = (
  origen: string,
  destino: string,
  centavos: number,
  porcentaje: number,
  actor: Actor,
): Tramo => ({
  origen,
  destino,
  monto: { centavos, moneda: 'USD' },
  porcentaje,
  actor,
})

export const MAPA_DEMO: MapaPlata = {
  total: { centavos: 150_000, moneda: 'USD' },
  tramos: [
    t('PayPal', 'Ingresos del mes', 60_000, 40, 'PERSONA'),
    t('Cliente de Chile', 'Ingresos del mes', 52_500, 35, 'PERSONA'),
    t('Wise', 'Ingresos del mes', 37_500, 25, 'PERSONA'),
    t('Ingresos del mes', 'alquiler', 50_000, 33.3, 'REPARTO'),
    t('Ingresos del mes', 'impuestos', 22_500, 15, 'REPARTO'),
    t('Ingresos del mes', 'emergencia', 15_000, 10, 'REPARTO'),
    t('Ingresos del mes', 'agente:ag-1', 15_000, 10, 'REPARTO'),
    t('Ingresos del mes', 'Libre', 47_500, 31.7, 'SIN_MOVER'),
    t('agente:ag-1', 'Cargador 65 W', 3_905, 26, 'AGENTE_CON_APROBACION'),
    t('agente:ag-1', 'Componentes', 1_840, 12.3, 'AGENTE_AUTORIZACION_PREVIA'),
    t('agente:ag-1', 'agente:ag-1 · sin usar', 9_255, 61.7, 'SIN_MOVER'),
    t('alquiler', 'alquiler · sin usar', 50_000, 100, 'SIN_MOVER'),
    t('impuestos', 'impuestos · sin usar', 22_500, 100, 'SIN_MOVER'),
    t('emergencia', 'emergencia · sin usar', 15_000, 100, 'SIN_MOVER'),
  ],
}

// Un mes completo para la demo: varias entradas (incluidas ventas), reparto y
// varias compras del agente. Los porcentajes se calculan para que siempre cuadren.
type Fila = [origen: string, destino: string, centavos: number, actor: Actor]

function armar(filas: Fila[]): MapaPlata {
  const base = new Map<string, number>()
  for (const [o, , c] of filas) base.set(o, (base.get(o) ?? 0) + c)
  const totalEntradas = filas
    .filter(([, d]) => d === 'Ingresos del mes')
    .reduce((s, [, , c]) => s + c, 0)
  return {
    total: { centavos: totalEntradas, moneda: 'USD' },
    tramos: filas.map(([o, d, c, a]) => {
      const sobre = d === 'Ingresos del mes' ? totalEntradas : (base.get(o) ?? c)
      return t(o, d, c, Math.round((c * 1000) / sobre) / 10, a)
    }),
  }
}

export const MAPA_DEMO_COMPLETO: MapaPlata = armar([
  ['PayPal', 'Ingresos del mes', 60_000, 'PERSONA'],
  ['Cliente de Chile', 'Ingresos del mes', 52_500, 'PERSONA'],
  ['Wise', 'Ingresos del mes', 37_500, 'PERSONA'],
  ['Ventas de la tienda', 'Ingresos del mes', 30_000, 'PERSONA'],
  ['Ingresos del mes', 'alquiler', 50_000, 'REPARTO'],
  ['Ingresos del mes', 'impuestos', 27_000, 'REPARTO'],
  ['Ingresos del mes', 'emergencia', 18_000, 'REPARTO'],
  ['Ingresos del mes', 'servicios', 12_000, 'REPARTO'],
  ['Ingresos del mes', 'agente:ag-1', 18_000, 'REPARTO'],
  ['Ingresos del mes', 'Libre', 55_000, 'SIN_MOVER'],
  ['servicios', 'Luz y agua', 8_000, 'PERSONA'],
  ['servicios', 'servicios · sin usar', 4_000, 'SIN_MOVER'],
  ['agente:ag-1', 'Cargador 65 W', 3_905, 'AGENTE_CON_APROBACION'],
  ['agente:ag-1', 'Repuesto de teclado', 3_150, 'AGENTE_CON_APROBACION'],
  ['agente:ag-1', 'Insumos de empaque', 2_500, 'AGENTE_CON_APROBACION'],
  ['agente:ag-1', 'Componentes', 1_840, 'AGENTE_AUTORIZACION_PREVIA'],
  ['agente:ag-1', 'Suscripción de diseño', 1_200, 'AGENTE_AUTORIZACION_PREVIA'],
  ['agente:ag-1', 'agente:ag-1 · sin usar', 5_405, 'SIN_MOVER'],
  ['alquiler', 'alquiler · sin usar', 50_000, 'SIN_MOVER'],
  ['impuestos', 'impuestos · sin usar', 27_000, 'SIN_MOVER'],
  ['emergencia', 'emergencia · sin usar', 18_000, 'SIN_MOVER'],
])
