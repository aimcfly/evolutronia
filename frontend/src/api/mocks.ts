import type {
  Agente,
  Cuenta,
  Finanzas,
  Movimiento,
  Operacion,
  PropuestaReparto,
  Solicitud,
} from './tipos'

export const cuentaEjemplo: Cuenta = {
  saldo_principal: { centavos: 24500, moneda: 'USD' },
}

export const agentesEjemplo: Agente[] = [
  {
    id: 'ag-1',
    nombre: 'Agente de compras',
    cupo_disponible: { centavos: 10000, moneda: 'USD' },
    reglas: {
      tope_por_compra: { centavos: 6000, moneda: 'USD' },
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
    resumen: 'Comprar cargador USB-C 65W Lenovo por US$ 39,05',
    agente_id: 'ag-1',
    solicitud_id: 'sol-1',
    monto: { centavos: 3905, moneda: 'USD' },
    estado: 'PENDIENTE',
    vence_en: '2026-11-29T00:15:00Z',
    codigo_demo: '482913',
  },
]

export const movimientosEjemplo: Movimiento[] = [
  {
    id: 'mov-1',
    tipo: 'REPARTO',
    agente_id: null,
    operacion_id: 'op-100',
    monto: { centavos: 60000, moneda: 'USD' },
    fecha: '2026-11-28T14:20:00Z',
    explicacion:
      'Reparto del ingreso Pago cliente de Chile: US$ 250,00 a alquiler, US$ 120,00 a impuestos, US$ 100,00 al cupo del agente y US$ 130,00 a emergencia.',
    cupo_despues: null,
  },
]

export const finanzasEjemplo: Finanzas = {
  ingresos_del_mes: { centavos: 60000, moneda: 'USD' },
  obligaciones_reservadas: { centavos: 37000, moneda: 'USD' },
  gastado_en_el_mes: { centavos: 3905, moneda: 'USD' },
  libre: { centavos: 24500, moneda: 'USD' },
  alcancias: [
    { nombre: 'alquiler', saldo: { centavos: 25000, moneda: 'USD' } },
    { nombre: 'impuestos', saldo: { centavos: 12000, moneda: 'USD' } },
    { nombre: 'emergencia', saldo: { centavos: 13000, moneda: 'USDT' } },
    { nombre: 'agente:ag-1', saldo: { centavos: 10000, moneda: 'USD' } },
  ],
  plan: {
    reglas: [
      { alcancia: 'alquiler', tipo: 'FIJO', valor: 25000, moneda: null },
      { alcancia: 'impuestos', tipo: 'PORCENTAJE', valor: 20, moneda: null },
      { alcancia: 'emergencia', tipo: 'PORCENTAJE', valor: 15, moneda: 'USDT' },
    ],
  },
}

export const solicitudEjemplo: Solicitud = {
  id: 'sol-1',
  agente_id: 'ag-1',
  descripcion: 'Cargador para laptop Lenovo ThinkPad E14',
  categoria: 'electronica',
  presupuesto_max: { centavos: 4500, moneda: 'USD' },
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
        precio: { centavos: 3905, moneda: 'USD' },
        comercio: 'Tienda simulada',
        atributos: { conector: 'USB-C', potencia: '65W' },
      },
      coincidencia: 95,
      razones: [
        {
          codigo: 'DENTRO_DEL_CUPO',
          texto: 'Cuesta US$ 39,05 y quedan US$ 100,00 de cupo.',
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
  ingreso: { centavos: 60000, moneda: 'USD' },
  aportes: [
    {
      alcancia: 'alquiler',
      pedido: { centavos: 25000, moneda: 'USD' },
      asignado: { centavos: 25000, moneda: 'USD' },
      razon: { codigo: 'CUBIERTO', texto: 'Monto fijo cubierto por prioridad 1.', cumple: true },
      moneda_destino: null,
    },
  ],
  libre: { centavos: 35000, moneda: 'USD' },
  explicacion: 'Se asignaron US$ 250,00 a alquiler y quedan US$ 350,00 disponibles.',
  operacion: {
    id: 'op-102',
    tipo: 'REPARTO',
    resumen: 'Repartir ingreso de US$ 600,00 en alcancías',
    monto: { centavos: 60000, moneda: 'USD' },
    estado: 'PENDIENTE',
    vence_en: '2026-11-29T00:15:00Z',
    codigo_demo: '731042',
  },
}
