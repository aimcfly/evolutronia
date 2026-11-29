import { useEffect, useState } from 'react'
import type { ClienteApi } from '../api/cliente'
import { finanzasEjemplo, movimientosEjemplo, operacionesEjemplo } from '../api/mocks'
import type { Finanzas, Movimiento, Operacion } from '../api/tipos'
import { formatearDinero } from '../lib/dinero'
import { Constelacion, ConstelacionConectada } from '../mapa/Constelacion'
import { MAPA_DEMO_COMPLETO } from '../mapa/datosDemo'
import './Inicio.css'

interface PropsInicio {
  api: ClienteApi
  onNavegar: (destino: string) => void
}

interface EstadoInicio {
  finanzas: Finanzas
  pendientes: Operacion[]
  movimientos: Movimiento[]
  usaBackendReal: boolean
}

function nombreAlcancia(nombre: string): string {
  if (nombre.startsWith('agente:')) return 'Cupo del agente'
  return nombre.charAt(0).toUpperCase() + nombre.slice(1)
}

function formatearFechaCorta(iso: string): string {
  const fecha = new Date(iso)
  if (Number.isNaN(fecha.getTime())) return iso
  return fecha.toLocaleDateString('es-AR', { day: 'numeric', month: 'short' })
}

export function Inicio({ api, onNavegar }: PropsInicio) {
  const [estado, setEstado] = useState<EstadoInicio>({
    finanzas: finanzasEjemplo,
    pendientes: operacionesEjemplo,
    movimientos: movimientosEjemplo,
    usaBackendReal: false,
  })

  useEffect(() => {
    let activo = true

    Promise.all([
      api.obtenerFinanzas(),
      api.obtenerMapaFinanzas(),
      api.listarOperaciones('PENDIENTE').catch(() => [] as Operacion[]),
      api.listarMovimientos().catch(() => [] as Movimiento[]),
    ])
      .then(([finanzas, mapa, pendientes, movimientos]) => {
        if (!activo) return
        const hayDatosReales =
          mapa.tramos.length > 0 ||
          finanzas.alcancias.length > 0 ||
          finanzas.ingresos_del_mes.centavos > 0
        if (!hayDatosReales) return
        setEstado({
          finanzas,
          pendientes,
          movimientos,
          usaBackendReal: true,
        })
      })
      .catch(() => {
        // Sin backend local activo: conserva el estado coherente derivado de MAPA_DEMO_COMPLETO.
      })

    return () => {
      activo = false
    }
  }, [api])

  const totalAlcancias = estado.finanzas.alcancias.reduce(
    (acc, item) => acc + item.saldo.centavos,
    0,
  )

  return (
    <div className="inicio">
      <header className="inicio-encabezado">
        <div>
          <h1>Tu plata del mes</h1>
          <p>
            Saldo libre de {formatearDinero(estado.finanzas.libre)} y{' '}
            {formatearDinero(estado.finanzas.obligaciones_reservadas)} apartados en alcancías.
          </p>
        </div>

        <div className="inicio-acciones">
          {estado.pendientes.length > 0 ? (
            <button type="button" className="btn btn-sutil" onClick={() => onNavegar('/bandeja')}>
              Revisar bandeja ({estado.pendientes.length})
            </button>
          ) : null}
          <button type="button" className="btn btn-primario" onClick={() => onNavegar('/compra')}>
            Pedir compra
          </button>
        </div>
      </header>

      <div className="inicio-mapa">
        {estado.usaBackendReal ? (
          <ConstelacionConectada conTitulo={false} />
        ) : (
          <Constelacion datos={MAPA_DEMO_COMPLETO} conTitulo={false} />
        )}
      </div>

      <div className="inicio-detalle">
        <section className="superficie bloque-lista">
          <div className="bloque-cabecera">
            <h2>Alcancías</h2>
            <button type="button" className="enlace-accion" onClick={() => onNavegar('/finanzas')}>
              Plan de reparto
            </button>
          </div>

          <div className="lista-alcancias">
            {estado.finanzas.alcancias.map((alcancia) => {
              const pct =
                totalAlcancias > 0
                  ? Math.round((alcancia.saldo.centavos * 100) / totalAlcancias)
                  : 0
              const esAgente = alcancia.nombre.startsWith('agente:')
              return (
                <div key={alcancia.nombre} className="fila-alcancia">
                  <div className="fila-alcancia-top">
                    <span className="fila-alcancia-nombre">{nombreAlcancia(alcancia.nombre)}</span>
                    <span className="monto">{formatearDinero(alcancia.saldo)}</span>
                  </div>
                  <div className="pista-progreso">
                    <div
                      className={esAgente ? 'relleno-progreso relleno-agente' : 'relleno-progreso'}
                      style={{ width: `${Math.max(6, pct)}%` }}
                    />
                  </div>
                </div>
              )
            })}
          </div>
        </section>

        <section className="superficie bloque-lista">
          <div className="bloque-cabecera">
            <h2>Última actividad</h2>
            <button type="button" className="enlace-accion" onClick={() => onNavegar('/historial')}>
              Ver historial
            </button>
          </div>

          <div className="lista-actividad">
            {estado.pendientes.map((op) => (
              <div key={op.id} className="fila-actividad">
                <div className="fila-actividad-top">
                  <span className="badge badge-aprobar">Esperando código</span>
                  <span className="monto">{formatearDinero(op.monto)}</span>
                </div>
                <p className="fila-actividad-texto">{op.resumen}</p>
              </div>
            ))}

            {estado.movimientos.map((mov) => (
              <div key={mov.id} className="fila-actividad">
                <div className="fila-actividad-top">
                  <div className="fila-actividad-meta">
                    <span
                      className={
                        mov.tipo === 'REPARTO' ? 'badge badge-ejecutar' : 'badge badge-acento'
                      }
                    >
                      {mov.tipo === 'REPARTO' ? 'Reparto' : 'Compra'}
                    </span>
                    <span className="fila-actividad-fecha">{formatearFechaCorta(mov.fecha)}</span>
                  </div>
                  <span className="monto">{formatearDinero(mov.monto)}</span>
                </div>
                <p className="fila-actividad-texto">{mov.explicacion}</p>
              </div>
            ))}

            {estado.pendientes.length === 0 && estado.movimientos.length === 0 ? (
              <p className="fila-actividad-texto">
                Todavía no hay movimientos registrados. Registra un ingreso o pide tu primera
                compra.
              </p>
            ) : null}
          </div>
        </section>
      </div>
    </div>
  )
}
