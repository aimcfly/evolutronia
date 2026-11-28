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
