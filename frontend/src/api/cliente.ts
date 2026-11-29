import { MAPA_DEMO_COMPLETO } from '../mapa/datosDemo'
import {
  agentesEjemplo,
  cuentaEjemplo,
  finanzasEjemplo,
  movimientosEjemplo,
  operacionesEjemplo,
  propuestaRepartoEjemplo,
  solicitudEjemplo,
} from './mocks'
import type {
  Agente,
  Cuenta,
  Dinero,
  ErrorApi,
  EstadoOperacion,
  Finanzas,
  MapaPlata,
  ModoApi,
  Movimiento,
  Operacion,
  PlanReparto,
  PropuestaReparto,
  ReglasEntrada,
  Solicitud,
  SolicitudNueva,
} from './tipos'

export class ErrorClienteApi extends Error {
  readonly codigo: string
  readonly status: number

  constructor(codigo: string, mensaje: string, status: number) {
    super(mensaje)
    this.name = 'ErrorClienteApi'
    this.codigo = codigo
    this.status = status
  }
}

export interface ClienteApi {
  readonly modo: ModoApi
  obtenerSalud(): Promise<{ estado: string }>
  obtenerCuenta(): Promise<Cuenta>
  listarAgentes(): Promise<Agente[]>
  crearAgente(entrada: { nombre: string; cupo: Dinero; reglas: ReglasEntrada }): Promise<Agente>
  actualizarReglas(agenteId: string, reglas: ReglasEntrada): Promise<Agente>
  asignarCupo(agenteId: string, monto: Dinero): Promise<Agente>
  congelarAgente(agenteId: string): Promise<{ agente_id: string; congelado: boolean }>
  descongelarAgente(agenteId: string): Promise<{ agente_id: string; congelado: boolean }>
  solicitarCompra(agenteId: string, solicitud: SolicitudNueva): Promise<Solicitud>
  listarOperaciones(estado?: EstadoOperacion): Promise<Operacion[]>
  aprobarOperacion(operacionId: string, codigo: string): Promise<Movimiento>
  rechazarOperacion(operacionId: string): Promise<Operacion>
  listarMovimientos(agenteId?: string): Promise<Movimiento[]>
  obtenerFinanzas(): Promise<Finanzas>
  obtenerMapaFinanzas(): Promise<MapaPlata>
  guardarPlanReparto(plan: PlanReparto): Promise<Finanzas>
  registrarIngreso(entrada: { monto: Dinero; concepto: string }): Promise<PropuestaReparto>
}

interface OpcionesCliente {
  modo?: ModoApi
  baseUrl?: string
  fetcher?: typeof fetch
}

export function crearClienteApi(opciones: OpcionesCliente = {}): ClienteApi {
  const modo = opciones.modo ?? 'simulado'
  const baseUrl = opciones.baseUrl ?? '/api'
  const fetcher = opciones.fetcher ?? fetch

  async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
    const respuesta = await fetcher(`${baseUrl}${ruta}`, {
      headers: { 'Content-Type': 'application/json', ...init?.headers },
      ...init,
    })

    if (!respuesta.ok) {
      let cuerpo: Partial<ErrorApi> | null = null
      try {
        cuerpo = (await respuesta.json()) as Partial<ErrorApi>
      } catch {
        cuerpo = null
      }
      const codigo = cuerpo?.error?.codigo ?? `HTTP_${respuesta.status}`
      const mensaje = cuerpo?.error?.mensaje ?? 'No se pudo completar la operación con el servidor.'
      throw new ErrorClienteApi(codigo, mensaje, respuesta.status)
    }

    return (await respuesta.json()) as T
  }

  if (modo === 'simulado') {
    return {
      modo,
      obtenerSalud: async () => ({ estado: 'ok' }),
      obtenerCuenta: async () => cuentaEjemplo,
      listarAgentes: async () => agentesEjemplo,
      crearAgente: async ({ nombre, cupo, reglas }) => ({
        id: 'ag-nuevo',
        nombre,
        cupo_disponible: cupo,
        reglas,
      }),
      actualizarReglas: async (agenteId, reglas) => ({
        ...agentesEjemplo[0],
        id: agenteId,
        reglas,
      }),
      asignarCupo: async (agenteId, monto) => ({
        ...agentesEjemplo[0],
        id: agenteId,
        cupo_disponible: {
          centavos: agentesEjemplo[0].cupo_disponible.centavos + monto.centavos,
          moneda: monto.moneda,
        },
      }),
      congelarAgente: async (agenteId) => ({ agente_id: agenteId, congelado: true }),
      descongelarAgente: async (agenteId) => ({ agente_id: agenteId, congelado: false }),
      solicitarCompra: async (agenteId, solicitud) => ({
        ...solicitudEjemplo,
        agente_id: agenteId,
        ...solicitud,
      }),
      listarOperaciones: async (estado) =>
        estado ? operacionesEjemplo.filter((op) => op.estado === estado) : operacionesEjemplo,
      aprobarOperacion: async (operacionId) => ({
        ...movimientosEjemplo[0],
        operacion_id: operacionId,
      }),
      rechazarOperacion: async (operacionId) => ({
        ...operacionesEjemplo[0],
        id: operacionId,
        estado: 'RECHAZADA',
      }),
      listarMovimientos: async (agenteId) =>
        agenteId
          ? movimientosEjemplo.filter((mov) => mov.agente_id === agenteId)
          : movimientosEjemplo,
      obtenerFinanzas: async () => finanzasEjemplo,
      obtenerMapaFinanzas: async () => MAPA_DEMO_COMPLETO,
      guardarPlanReparto: async (plan) => ({ ...finanzasEjemplo, plan }),
      registrarIngreso: async () => propuestaRepartoEjemplo,
    }
  }

  return {
    modo,
    obtenerSalud: () => pedir('/health'),
    obtenerCuenta: () => pedir('/cuenta'),
    listarAgentes: () => pedir('/agentes'),
    crearAgente: (entrada) => pedir('/agentes', { method: 'POST', body: JSON.stringify(entrada) }),
    actualizarReglas: (agenteId, reglas) =>
      pedir(`/agentes/${encodeURIComponent(agenteId)}/reglas`, {
        method: 'PUT',
        body: JSON.stringify(reglas),
      }),
    asignarCupo: (agenteId, monto) =>
      pedir(`/agentes/${encodeURIComponent(agenteId)}/cupo`, {
        method: 'POST',
        body: JSON.stringify({ monto }),
      }),
    congelarAgente: (agenteId) =>
      pedir(`/agentes/${encodeURIComponent(agenteId)}/congelar`, { method: 'POST' }),
    descongelarAgente: (agenteId) =>
      pedir(`/agentes/${encodeURIComponent(agenteId)}/descongelar`, { method: 'POST' }),
    solicitarCompra: (agenteId, solicitud) =>
      pedir(`/agentes/${encodeURIComponent(agenteId)}/solicitudes`, {
        method: 'POST',
        body: JSON.stringify(solicitud),
      }),
    listarOperaciones: (estado) =>
      pedir(estado ? `/operaciones?estado=${encodeURIComponent(estado)}` : '/operaciones'),
    aprobarOperacion: (operacionId, codigo) =>
      pedir(`/operaciones/${encodeURIComponent(operacionId)}/aprobar`, {
        method: 'POST',
        body: JSON.stringify({ codigo }),
      }),
    rechazarOperacion: (operacionId) =>
      pedir(`/operaciones/${encodeURIComponent(operacionId)}/rechazar`, { method: 'POST' }),
    listarMovimientos: (agenteId) =>
      pedir(agenteId ? `/movimientos?agente_id=${encodeURIComponent(agenteId)}` : '/movimientos'),
    obtenerFinanzas: () => pedir('/finanzas'),
    obtenerMapaFinanzas: () => pedir('/finanzas/mapa'),
    guardarPlanReparto: (plan) =>
      pedir('/finanzas/plan', { method: 'PUT', body: JSON.stringify(plan) }),
    registrarIngreso: (entrada) =>
      pedir('/finanzas/ingresos', { method: 'POST', body: JSON.stringify(entrada) }),
  }
}
