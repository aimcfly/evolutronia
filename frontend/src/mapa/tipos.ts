// Forma de GET /api/finanzas/mapa (docs/contrato-api.yaml, esquema MapaPlata).
import type { Dinero } from '../lib/dinero'

export type Actor =
  'PERSONA' | 'REPARTO' | 'AGENTE_CON_APROBACION' | 'AGENTE_AUTORIZACION_PREVIA' | 'SIN_MOVER'

export interface Tramo {
  origen: string
  destino: string
  monto: Dinero
  porcentaje: number
  actor: Actor
}

export interface MapaPlata {
  total: Dinero
  tramos: Tramo[]
}
