import { MAPA_DEMO_COMPLETO } from '../mapa/datosDemo'
import type {
  Agente,
  Alcancia,
  Cuenta,
  Finanzas,
  MapaPlata,
  Movimiento,
  Operacion,
  PropuestaReparto,
  Solicitud,
} from './tipos'

// Deriva los montos de ejemplo directamente de MAPA_DEMO_COMPLETO (#22)
// para que mapa, alcancías y tarjetas coincidan al centavo.
function derivarFinanzasDeMapa(mapa: MapaPlata): Finanzas {
  const moneda = mapa.total.moneda
  const alcancias: Alcancia[] = mapa.tramos
    .filter((t) => t.origen === 'Ingresos del mes' && t.destino !== 'Libre')
    .map((t) => ({ nombre: t.destino, saldo: t.monto }))

  const libre = mapa.tramos.find((t) => t.origen === 'Ingresos del mes' && t.destino === 'Libre')
    ?.monto ?? { centavos: 0, moneda }

  const obligacionesCentavos = alcancias
    .filter((a) => !a.nombre.startsWith('agente:'))
    .reduce((acc, a) => acc + a.saldo.centavos, 0)

  const gastadoCentavos = mapa.tramos
    .filter(
      (t) =>
        t.origen !== 'Ingresos del mes' &&
        t.destino !== 'Ingresos del mes' &&
        t.actor !== 'SIN_MOVER',
    )
    .reduce((acc, t) => acc + t.monto.centavos, 0)

  return {
    ingresos_del_mes: mapa.total,
    obligaciones_reservadas: { centavos: obligacionesCentavos, moneda },
    gastado_en_el_mes: { centavos: gastadoCentavos, moneda },
    libre,
    alcancias,
    plan: {
      reglas: [
        { alcancia: 'alquiler', tipo: 'FIJO', valor: 50_000, moneda: null },
        { alcancia: 'impuestos', tipo: 'PORCENTAJE', valor: 15, moneda: null },
        { alcancia: 'emergencia', tipo: 'PORCENTAJE', valor: 10, moneda: null },
        { alcancia: 'servicios', tipo: 'FIJO', valor: 12_000, moneda: null },
      ],
    },
  }
}

export const finanzasEjemplo: Finanzas = derivarFinanzasDeMapa(MAPA_DEMO_COMPLETO)

export const cuentaEjemplo: Cuenta = {
  saldo_principal: finanzasEjemplo.libre,
}

const cupoRestanteAgente = MAPA_DEMO_COMPLETO.tramos.find(
  (t) => t.destino === 'agente:ag-1 · sin usar',
)?.monto ?? {
  centavos: 5_405,
  moneda: 'USD',
}

export const agentesEjemplo: Agente[] = [
  {
    id: 'ag-1',
    nombre: 'Agente de compras',
    cupo_disponible: cupoRestanteAgente,
    reglas: {
      tope_por_compra: { centavos: 6_000, moneda: 'USD' },
      categorias_permitidas: ['electronica', 'accesorios'],
      marcas_vetadas: ['GenericaX'],
      comercios_vinculados: ['Tienda simulada'],
      umbral_coincidencia: 80,
      automatico: false,
      tope_automatico: null,
    },
  },
]

export const operacionesEjemplo: Operacion[] = [
  {
    id: 'op-101',
    tipo: 'COMPRA',
    resumen: 'Comprar cargador USB-C 65 W por US$ 39,05',
    agente_id: 'ag-1',
    solicitud_id: 'sol-1',
    monto: { centavos: 3_905, moneda: 'USD' },
    estado: 'PENDIENTE',
    vence_en: '2026-11-29T00:15:00Z',
    codigo_demo: '482913',
  },
]

export const movimientosEjemplo: Movimiento[] = [
  {
    id: 'mov-1',
    tipo: 'COMPRA',
    agente_id: 'ag-1',
    operacion_id: 'op-99',
    monto: { centavos: 1_840, moneda: 'USD' },
    fecha: '2026-11-28T16:10:00Z',
    explicacion:
      'Compra con autorización previa: Componentes por US$ 18,40 dentro del cupo del agente.',
    cupo_despues: cupoRestanteAgente,
  },
  {
    id: 'mov-2',
    tipo: 'REPARTO',
    agente_id: null,
    operacion_id: 'op-98',
    monto: MAPA_DEMO_COMPLETO.total,
    fecha: '2026-11-28T14:20:00Z',
    explicacion:
      'Reparto del mes: US$ 500,00 a alquiler, US$ 270,00 a impuestos, US$ 180,00 a emergencia, US$ 120,00 a servicios y US$ 180,00 al cupo del agente.',
    cupo_despues: null,
  },
]

export const solicitudEjemplo: Solicitud = {
  id: 'sol-1',
  agente_id: 'ag-1',
  descripcion: 'Cargador para laptop Lenovo ThinkPad E14',
  categoria: 'electronica',
  presupuesto_max: { centavos: 4_500, moneda: 'USD' },
  atributos: { conector: 'USB-C', potencia: '65W' },
  marcas_preferidas: ['Lenovo'],
  decision: {
    veredicto: 'PEDIR_APROBACION',
    elegido: {
      producto: {
        id: 'prod-1',
        titulo: 'Cargador Lenovo USB-C 65W original',
        marca: 'Lenovo',
        categoria: 'electronica',
        precio: { centavos: 3_905, moneda: 'USD' },
        comercio: 'Tienda simulada',
        atributos: { conector: 'USB-C', potencia: '65W' },
      },
      coincidencia: 95,
      razones: [
        {
          codigo: 'DENTRO_DEL_CUPO',
          texto: 'Cuesta US$ 39,05 y queda cupo disponible.',
          cumple: true,
        },
        {
          codigo: 'REQUISITOS_CUMPLIDOS',
          texto: 'Cumple conector USB-C y potencia 65W.',
          cumple: true,
        },
      ],
    },
    alternativas: [],
    razones: [
      {
        codigo: 'REQUIERE_APROBACION',
        texto: 'La autorización previa está desactivada; necesita tu código.',
        cumple: true,
      },
    ],
    explicacion:
      'Se eligió el cargador Lenovo USB-C 65W (95 % de coincidencia) por US$ 39,05. Falta tu aprobación con código.',
  },
  operacion: operacionesEjemplo[0],
  movimiento: null,
}

export const propuestaRepartoEjemplo: PropuestaReparto = {
  ingreso: { centavos: 60_000, moneda: 'USD' },
  aportes: [
    {
      alcancia: 'alquiler',
      pedido: { centavos: 50_000, moneda: 'USD' },
      asignado: { centavos: 50_000, moneda: 'USD' },
      razon: { codigo: 'CUBIERTO', texto: 'Monto fijo cubierto por prioridad 1.', cumple: true },
      moneda_destino: null,
    },
  ],
  libre: { centavos: 10_000, moneda: 'USD' },
  explicacion: 'Se asignaron US$ 500,00 a alquiler y quedan US$ 100,00 disponibles.',
  operacion: {
    id: 'op-102',
    tipo: 'REPARTO',
    resumen: 'Repartir ingreso de US$ 600,00 en alcancías',
    monto: { centavos: 60_000, moneda: 'USD' },
    estado: 'PENDIENTE',
    vence_en: '2026-11-29T00:15:00Z',
    codigo_demo: '731042',
  },
}
