import type { Dinero } from '../lib/dinero'
import type { MapaPlata } from '../mapa/tipos'

export type { Dinero, MapaPlata }

export interface Cuenta {
  saldo_principal: Dinero
}

export interface ReglasEntrada {
  tope_por_compra: Dinero
  categorias_permitidas?: string[]
  marcas_vetadas?: string[]
  comercios_vinculados?: string[]
  umbral_coincidencia: number
  automatico: boolean
  tope_automatico?: Dinero | null
}

export interface Reglas extends ReglasEntrada {
  congelado?: boolean
}

export interface Agente {
  id: string
  nombre: string
  cupo_disponible: Dinero
  reglas: Reglas
}

export interface SolicitudNueva {
  descripcion: string
  categoria: string
  presupuesto_max: Dinero
  atributos?: Record<string, string>
  marcas_preferidas?: string[]
}

export interface Producto {
  id: string
  titulo: string
  marca: string
  categoria: string
  precio: Dinero
  comercio: string
  atributos?: Record<string, string>
}

export interface Razon {
  codigo: string
  texto: string
  cumple: boolean
}

export interface Candidato {
  producto: Producto
  coincidencia: number
  razones: Razon[]
}

export type Veredicto = 'EJECUTAR' | 'PEDIR_APROBACION' | 'RECHAZAR'

export interface Decision {
  veredicto: Veredicto
  elegido?: Candidato | null
  alternativas: Candidato[]
  razones: Razon[]
  explicacion: string
}

export type EstadoOperacion = 'PENDIENTE' | 'APROBADA' | 'RECHAZADA' | 'VENCIDA' | 'EJECUTADA'
export type TipoOperacion = 'COMPRA' | 'REPARTO'

export interface Operacion {
  id: string
  tipo: TipoOperacion
  resumen: string
  agente_id?: string | null
  solicitud_id?: string | null
  monto: Dinero
  estado: EstadoOperacion
  vence_en: string
  codigo_demo?: string | null
}

export interface Movimiento {
  id: string
  tipo: TipoOperacion
  agente_id?: string | null
  operacion_id: string
  monto: Dinero
  fecha: string
  explicacion: string
  cupo_despues?: Dinero | null
}

export interface Solicitud extends SolicitudNueva {
  id: string
  agente_id: string
  decision: Decision
  operacion?: Operacion | null
  movimiento?: Movimiento | null
}

export interface Alcancia {
  nombre: string
  saldo: Dinero
}

export type TipoAporte = 'FIJO' | 'PORCENTAJE'

export interface ReglaReparto {
  alcancia: string
  tipo: TipoAporte
  valor: number
  moneda?: string | null
}

export interface PlanReparto {
  reglas: ReglaReparto[]
}

export interface AporteReparto {
  alcancia: string
  pedido: Dinero
  asignado: Dinero
  razon: Razon
  moneda_destino?: string | null
}

export interface PropuestaReparto {
  ingreso: Dinero
  aportes: AporteReparto[]
  libre: Dinero
  explicacion: string
  operacion: Operacion
}

export interface AlertaFinanzas {
  codigo: string
  texto: string
}

export interface Finanzas {
  ingresos_del_mes: Dinero
  obligaciones_reservadas: Dinero
  gastado_en_el_mes: Dinero
  libre: Dinero
  alcancias: Alcancia[]
  plan: PlanReparto
  alertas?: AlertaFinanzas[]
}

export interface ErrorApi {
  error: {
    codigo: string
    mensaje: string
  }
}

export type ModoApi = 'simulado' | 'real'
