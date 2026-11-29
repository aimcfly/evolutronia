import { useEffect, useMemo, useState } from 'react'
import type { ClienteApi } from '../api/cliente'
import { movimientosEjemplo } from '../api/mocks'
import type { Movimiento, TipoOperacion } from '../api/tipos'
import { formatearDinero } from '../lib/dinero'
import './Historial.css'

interface PropsHistorial {
  api: ClienteApi
  onNavegar: (destino: string) => void
}

type FiltroTipo = 'TODOS' | TipoOperacion

function claveDia(iso: string): string {
  const fecha = new Date(iso)
  if (Number.isNaN(fecha.getTime())) return 'Sin fecha'
  return fecha.toLocaleDateString('es-AR', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
}

function capitalizar(texto: string): string {
  return texto ? texto.charAt(0).toUpperCase() + texto.slice(1) : texto
}

function formatearHora(iso: string): string {
  const fecha = new Date(iso)
  if (Number.isNaN(fecha.getTime())) return ''
  return fecha.toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' })
}

function IconoMovimiento({ tipo }: { tipo: TipoOperacion }) {
  if (tipo === 'REPARTO') {
    return (
      <span className="mov-avatar mov-avatar-reparto" aria-hidden="true">
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M12 5v14" />
          <path d="m18 13-6 6-6-6" />
        </svg>
      </span>
    )
  }

  return (
    <span className="mov-avatar mov-avatar-compra" aria-hidden="true">
      <svg
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M5 7h14l-1.5 11h-11L5 7Z" />
        <path d="M9 7V6a3 3 0 0 1 6 0v1" />
      </svg>
    </span>
  )
}

export function Historial({ api, onNavegar }: PropsHistorial) {
  const [movimientos, setMovimientos] = useState<Movimiento[]>(movimientosEjemplo)
  const [filtro, setFiltro] = useState<FiltroTipo>('TODOS')
  const [busqueda, setBusqueda] = useState('')

  useEffect(() => {
    let activo = true

    api
      .listarMovimientos()
      .then((lista) => {
        if (!activo) return
        setMovimientos(lista)
      })
      .catch(() => {
        // Sin backend local levantado: muestra los movimientos de ejemplo coherentes con la demo.
      })

    return () => {
      activo = false
    }
  }, [api])

  const ordenados = useMemo(
    () =>
      [...movimientos].sort((a, b) => {
        const ta = Date.parse(a.fecha)
        const tb = Date.parse(b.fecha)
        if (Number.isNaN(ta) || Number.isNaN(tb)) return 0
        return tb - ta
      }),
    [movimientos],
  )

  const visibles = useMemo(() => {
    const consulta = busqueda.trim().toLowerCase()
    return ordenados.filter((mov) => {
      if (filtro !== 'TODOS' && mov.tipo !== filtro) return false
      if (!consulta) return true
      return (
        mov.explicacion.toLowerCase().includes(consulta) ||
        mov.operacion_id.toLowerCase().includes(consulta)
      )
    })
  }, [ordenados, filtro, busqueda])

  const gruposPorDia = useMemo(() => {
    const mapa = new Map<string, Movimiento[]>()
    for (const mov of visibles) {
      const dia = capitalizar(claveDia(mov.fecha))
      const actual = mapa.get(dia) ?? []
      actual.push(mov)
      mapa.set(dia, actual)
    }
    return Array.from(mapa.entries())
  }, [visibles])

  const moneda = movimientos[0]?.monto.moneda ?? 'USD'
  const totalCompras = ordenados
    .filter((m) => m.tipo === 'COMPRA')
    .reduce((acc, m) => acc + m.monto.centavos, 0)
  const totalRepartos = ordenados
    .filter((m) => m.tipo === 'REPARTO')
    .reduce((acc, m) => acc + m.monto.centavos, 0)
  const cantidadCompras = ordenados.filter((m) => m.tipo === 'COMPRA').length
  const cantidadRepartos = ordenados.filter((m) => m.tipo === 'REPARTO').length

  return (
    <div className="historial">
      <header className="historial-encabezado">
        <div>
          <h1>Historial</h1>
          <p>
            Cada compra del agente y cada reparto de ingresos, guardados con su explicación
            completa.
          </p>
        </div>

        <div className="historial-tira" aria-label="Resumen del historial">
          <div className="tira-item">
            <span>Repartido</span>
            <strong className="monto tira-menta">
              {formatearDinero({ centavos: totalRepartos, moneda })}
            </strong>
          </div>
          <div className="tira-item">
            <span>Compras</span>
            <strong className="monto">{formatearDinero({ centavos: totalCompras, moneda })}</strong>
          </div>
          <div className="tira-item">
            <span>Registros</span>
            <strong className="monto">{ordenados.length}</strong>
          </div>
        </div>
      </header>

      <div className="historial-controles">
        <div className="filtro-segmentado" role="group" aria-label="Filtrar por tipo de movimiento">
          <button
            type="button"
            aria-pressed={filtro === 'TODOS'}
            onClick={() => setFiltro('TODOS')}
          >
            Todos ({ordenados.length})
          </button>
          <button
            type="button"
            aria-pressed={filtro === 'COMPRA'}
            onClick={() => setFiltro('COMPRA')}
          >
            Compras ({cantidadCompras})
          </button>
          <button
            type="button"
            aria-pressed={filtro === 'REPARTO'}
            onClick={() => setFiltro('REPARTO')}
          >
            Repartos ({cantidadRepartos})
          </button>
        </div>

        <div className="busqueda-envoltorio">
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            className="busqueda-icono"
            aria-hidden="true"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
          <input
            type="search"
            className="historial-busqueda"
            aria-label="Buscar en el historial"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            placeholder="Buscar por explicación u operación..."
          />
        </div>
      </div>

      {gruposPorDia.length === 0 ? (
        <section className="estado-bloque historial-vacio">
          <h2>
            {ordenados.length === 0
              ? 'Todavía no hay movimientos'
              : 'Sin resultados para este filtro'}
          </h2>
          <p>
            {ordenados.length === 0
              ? 'Cada compra o reparto aprobado quedará guardado aquí con su explicación.'
              : 'Prueba cambiar el tipo de movimiento o limpiar la búsqueda.'}
          </p>
          <div className="historial-vacio-acciones">
            {ordenados.length > 0 ? (
              <button
                type="button"
                className="btn btn-sutil"
                onClick={() => {
                  setFiltro('TODOS')
                  setBusqueda('')
                }}
              >
                Limpiar filtros
              </button>
            ) : (
              <>
                <button
                  type="button"
                  className="btn btn-primario"
                  onClick={() => onNavegar('/compra')}
                >
                  Pedir compra
                </button>
                <button
                  type="button"
                  className="btn btn-sutil"
                  onClick={() => onNavegar('/finanzas')}
                >
                  Registrar ingreso
                </button>
              </>
            )}
          </div>
        </section>
      ) : (
        <div className="historial-grupos">
          {gruposPorDia.map(([dia, items]) => (
            <section key={dia} className="historial-grupo">
              <h2 className="grupo-fecha">{dia}</h2>
              <div className="superficie ledger">
                {items.map((mov) => {
                  const esReparto = mov.tipo === 'REPARTO'
                  return (
                    <article key={mov.id} className="ledger-fila">
                      <IconoMovimiento tipo={mov.tipo} />

                      <div className="ledger-cuerpo">
                        <div className="ledger-titulo-fila">
                          <span className="ledger-tipo">
                            {esReparto ? 'Reparto de ingreso' : 'Compra del agente'}
                          </span>
                          <span className="ledger-hora">{formatearHora(mov.fecha)}</span>
                          <code className="ledger-ref">{mov.operacion_id}</code>
                        </div>
                        <p className="ledger-explicacion">{mov.explicacion}</p>
                        {mov.cupo_despues ? (
                          <span className="ledger-cupo">
                            Cupo restante:{' '}
                            <strong className="monto">{formatearDinero(mov.cupo_despues)}</strong>
                          </span>
                        ) : null}
                      </div>

                      <span
                        className={
                          esReparto
                            ? 'monto ledger-monto ledger-monto-positivo'
                            : 'monto ledger-monto'
                        }
                      >
                        {esReparto ? '+ ' : '− '}
                        {formatearDinero(mov.monto)}
                      </span>
                    </article>
                  )
                })}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  )
}
