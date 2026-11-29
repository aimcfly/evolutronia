import { describe, expect, it } from 'vitest'
import { crearClienteApi, ErrorClienteApi } from './cliente'

describe('crearClienteApi', () => {
  it('mantiene coherencia exacta entre finanzas y MAPA_DEMO_COMPLETO en modo simulado', async () => {
    const api = crearClienteApi({ modo: 'simulado' })
    const [finanzas, mapa, pendientes] = await Promise.all([
      api.obtenerFinanzas(),
      api.obtenerMapaFinanzas(),
      api.listarOperaciones('PENDIENTE'),
    ])

    expect(finanzas.ingresos_del_mes).toEqual(mapa.total)
    expect(finanzas.alcancias.find((a) => a.nombre === 'alquiler')?.saldo).toEqual({
      centavos: 50_000,
      moneda: 'USD',
    })
    expect(finanzas.alcancias.find((a) => a.nombre === 'agente:ag-1')?.saldo).toEqual({
      centavos: 18_000,
      moneda: 'USD',
    })
    expect(pendientes).toHaveLength(1)
    expect(pendientes[0].codigo_demo).toBe('482913')
  })

  it('traduce errores del contrato en modo real a ErrorClienteApi', async () => {
    const fetcherSimulado: typeof fetch = async () =>
      new Response(
        JSON.stringify({
          error: {
            codigo: 'CUPO_INSUFICIENTE',
            mensaje: 'El cupo disponible no alcanza para esta compra.',
          },
        }),
        { status: 409, headers: { 'Content-Type': 'application/json' } },
      )

    const api = crearClienteApi({ modo: 'real', fetcher: fetcherSimulado })

    await expect(
      api.asignarCupo('ag-1', { centavos: 999999, moneda: 'USD' }),
    ).rejects.toMatchObject({
      name: 'ErrorClienteApi',
      codigo: 'CUPO_INSUFICIENTE',
      status: 409,
    })

    try {
      await api.asignarCupo('ag-1', { centavos: 999999, moneda: 'USD' })
    } catch (error) {
      expect(error).toBeInstanceOf(ErrorClienteApi)
    }
  })
})
