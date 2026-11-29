import { useEffect, useState } from 'react'
import type { ClienteApi } from '../api/cliente'
import { operacionesEjemplo } from '../api/mocks'
import type { Movimiento, Operacion } from '../api/tipos'
import { formatearDinero } from '../lib/dinero'
import './Bandeja.css'

interface PropsBandeja {
  api: ClienteApi
  onNavegar: (destino: string) => void
  onCambioPendientes: (cantidad: number) => void
}

function operacionesDemoConVigencia(): Operacion[] {
  const quinceMin = new Date(Date.now() + 14 * 60_000 + 30_000).toISOString()
  return operacionesEjemplo.map((op) => ({ ...op, vence_en: quinceMin }))
}

function formatearRestante(venceEn: string, ahoraMs: number): { texto: string; vencida: boolean } {
  const limite = Date.parse(venceEn)
  if (Number.isNaN(limite)) return { texto: 'Sin vencimiento', vencida: false }
  const diffSeg = Math.floor((limite - ahoraMs) / 1000)
  if (diffSeg <= 0) return { texto: 'Vencida', vencida: true }
  const min = Math.floor(diffSeg / 60)
  const seg = diffSeg % 60
  return {
    texto: `Vence en ${String(min).padStart(2, '0')}:${String(seg).padStart(2, '0')}`,
    vencida: false,
  }
}

export function Bandeja({ api, onNavegar, onCambioPendientes }: PropsBandeja) {
  const [operaciones, setOperaciones] = useState<Operacion[]>(operacionesDemoConVigencia)
  const [usaBackendReal, setUsaBackendReal] = useState(false)
  const [codigos, setCodigos] = useState<Record<string, string>>({})
  const [errores, setErrores] = useState<Record<string, string>>({})
  const [procesandoId, setProcesandoId] = useState<string | null>(null)
  const [resultado, setResultado] = useState<{
    tipo: 'aprobada' | 'rechazada'
    texto: string
    movimiento?: Movimiento
  } | null>(null)
  const [ahoraMs, setAhoraMs] = useState<number>(() => Date.now())

  useEffect(() => {
    const intervalo = window.setInterval(() => setAhoraMs(Date.now()), 1000)
    return () => window.clearInterval(intervalo)
  }, [])

  useEffect(() => {
    let activo = true

    api
      .listarOperaciones('PENDIENTE')
      .then((lista) => {
        if (!activo) return
        setUsaBackendReal(true)
        setOperaciones(lista)
        onCambioPendientes(lista.length)
      })
      .catch(() => {
        // Sin backend local levantado: usa las operaciones de ejemplo con cuenta regresiva activa.
      })

    return () => {
      activo = false
    }
  }, [api, onCambioPendientes])

  function actualizarLista(nuevaLista: Operacion[]) {
    setOperaciones(nuevaLista)
    onCambioPendientes(nuevaLista.length)
  }

  async function manejarAprobar(op: Operacion, evento: React.FormEvent) {
    evento.preventDefault()
    const codigo = (codigos[op.id] ?? '').trim()
    if (!codigo) {
      setErrores((prev) => ({
        ...prev,
        [op.id]: 'Ingresa el código de verificación que llegó a tu correo.',
      }))
      return
    }

    setErrores((prev) => {
      const copia = { ...prev }
      delete copia[op.id]
      return copia
    })
    setProcesandoId(op.id)
    setResultado(null)

    try {
      if (usaBackendReal) {
        const movimiento = await api.aprobarOperacion(op.id, codigo)
        const restantes = operaciones.filter((item) => item.id !== op.id)
        actualizarLista(restantes)
        setResultado({
          tipo: 'aprobada',
          texto: movimiento.explicacion || `Operación aprobada por ${formatearDinero(op.monto)}.`,
          movimiento,
        })
      } else {
        if (op.codigo_demo && codigo !== op.codigo_demo) {
          throw new Error('Código incorrecto. Revisa el correo simulado de Belo.')
        }
        const restantes = operaciones.filter((item) => item.id !== op.id)
        actualizarLista(restantes)
        setResultado({
          tipo: 'aprobada',
          texto: `Operación aprobada y ejecutada: ${op.resumen}.`,
        })
      }
    } catch (err) {
      setErrores((prev) => ({
        ...prev,
        [op.id]: err instanceof Error ? err.message : 'No se pudo aprobar la operación.',
      }))
    } finally {
      setProcesandoId(null)
    }
  }

  async function manejarRechazar(op: Operacion) {
    setErrores((prev) => {
      const copia = { ...prev }
      delete copia[op.id]
      return copia
    })
    setProcesandoId(op.id)
    setResultado(null)

    try {
      if (usaBackendReal) {
        await api.rechazarOperacion(op.id)
      }
      const restantes = operaciones.filter((item) => item.id !== op.id)
      actualizarLista(restantes)
      setResultado({
        tipo: 'rechazada',
        texto: `Operación rechazada: ${op.resumen}. No se movió dinero.`,
      })
    } catch (err) {
      setErrores((prev) => ({
        ...prev,
        [op.id]: err instanceof Error ? err.message : 'No se pudo rechazar la operación.',
      }))
    } finally {
      setProcesandoId(null)
    }
  }

  const correosConCodigo = operaciones.filter((op) => Boolean(op.codigo_demo))

  return (
    <div className="bandeja">
      <header className="bandeja-encabezado">
        <div>
          <h1>Bandeja de aprobación</h1>
          <p>
            Cada compra o reparto que requiere tu permiso espera un código de un solo uso con
            vigencia de 15 minutos.
          </p>
        </div>
        <span className={operaciones.length > 0 ? 'badge badge-aprobar' : 'badge badge-ejecutar'}>
          {operaciones.length === 1 ? '1 pendiente' : `${operaciones.length} pendientes`}
        </span>
      </header>

      {resultado ? (
        <div
          className={resultado.tipo === 'aprobada' ? 'estado-bloque bandeja-ok' : 'estado-bloque'}
          role="status"
        >
          <div className="bandeja-resultado-top">
            <h3>{resultado.tipo === 'aprobada' ? 'Operación ejecutada' : 'Operación rechazada'}</h3>
            {resultado.movimiento?.cupo_despues ? (
              <span className="monto bandeja-cupo-despues">
                Cupo restante: {formatearDinero(resultado.movimiento.cupo_despues)}
              </span>
            ) : null}
          </div>
          <p>{resultado.texto}</p>
          {resultado.tipo === 'aprobada' ? (
            <div>
              <button
                type="button"
                className="btn btn-sutil"
                onClick={() => onNavegar('/historial')}
              >
                Ver en Historial
              </button>
            </div>
          ) : null}
        </div>
      ) : null}

      {operaciones.length === 0 ? (
        <section className="estado-bloque bandeja-vacia">
          <h2>Todo al día</h2>
          <p>No tienes operaciones pendientes de aprobación en este momento.</p>
          <div className="bandeja-vacia-acciones">
            <button type="button" className="btn btn-primario" onClick={() => onNavegar('/compra')}>
              Pedir compra
            </button>
            <button type="button" className="btn btn-sutil" onClick={() => onNavegar('/finanzas')}>
              Ir a Finanzas
            </button>
          </div>
        </section>
      ) : (
        <div className="bandeja-layout">
          <div className="bandeja-lista">
            {operaciones.map((op) => {
              const tiempo = formatearRestante(op.vence_en, ahoraMs)
              const ocupada = procesandoId === op.id
              const errorOp = errores[op.id]

              return (
                <form
                  key={op.id}
                  className="superficie op-card"
                  onSubmit={(e) => manejarAprobar(op, e)}
                >
                  <div className="op-cabecera">
                    <div className="op-badges">
                      <span
                        className={
                          op.tipo === 'REPARTO' ? 'badge badge-ejecutar' : 'badge badge-acento'
                        }
                      >
                        {op.tipo === 'REPARTO' ? 'Reparto' : 'Compra'}
                      </span>
                      <span
                        className={tiempo.vencida ? 'badge badge-rechazar' : 'badge badge-aprobar'}
                      >
                        {tiempo.texto}
                      </span>
                    </div>
                    <span className="monto op-monto">{formatearDinero(op.monto)}</span>
                  </div>

                  <p className="op-resumen">{op.resumen}</p>

                  {errorOp ? (
                    <div className="estado-bloque estado-bloque-error op-error" role="alert">
                      <p>{errorOp}</p>
                    </div>
                  ) : null}

                  <div className="op-controles">
                    <label className="op-codigo-campo">
                      <span className="campo-etiqueta">Código de verificación</span>
                      <input
                        type="text"
                        inputMode="numeric"
                        autoComplete="one-time-code"
                        value={codigos[op.id] ?? ''}
                        onChange={(e) => {
                          setCodigos((prev) => ({ ...prev, [op.id]: e.target.value }))
                          setErrores((prev) => {
                            if (!prev[op.id]) return prev
                            const copia = { ...prev }
                            delete copia[op.id]
                            return copia
                          })
                        }}
                        placeholder="Ej. 482913"
                        disabled={ocupada || tiempo.vencida}
                      />
                    </label>

                    <div className="op-botones">
                      <button
                        type="submit"
                        className="btn btn-primario"
                        disabled={ocupada || tiempo.vencida}
                      >
                        {ocupada ? 'Procesando...' : 'Aprobar'}
                      </button>
                      <button
                        type="button"
                        className="btn btn-sutil"
                        disabled={ocupada}
                        onClick={() => manejarRechazar(op)}
                      >
                        Rechazar
                      </button>
                    </div>
                  </div>
                </form>
              )
            })}
          </div>

          <aside className="superficie correo-simulado" aria-label="Correo simulado de Belo">
            <div className="correo-cabecera">
              <h2>Correo simulado</h2>
              <span className="badge badge-simulacion">Belo demo</span>
            </div>
            <p className="correo-subtitulo">
              En Belo real este código llega a tu casilla personal. Aquí lo ves para probar el flujo
              completo.
            </p>

            {correosConCodigo.length === 0 ? (
              <p className="correo-vacio">No hay códigos activos para mostrar.</p>
            ) : (
              <div className="correo-mensajes">
                {correosConCodigo.map((op) => (
                  <div key={`mail-${op.id}`} className="correo-item">
                    <div className="correo-item-top">
                      <span className="correo-asunto">Código de aprobación de Belo</span>
                      <span className="monto">{formatearDinero(op.monto)}</span>
                    </div>
                    <p className="correo-texto">{op.resumen}</p>
                    <div className="correo-codigo-fila">
                      <code className="correo-codigo">{op.codigo_demo}</code>
                      <button
                        type="button"
                        className="btn btn-sutil btn-compacto"
                        onClick={() => {
                          setCodigos((prev) => ({
                            ...prev,
                            [op.id]: op.codigo_demo ?? '',
                          }))
                          setErrores((prev) => {
                            if (!prev[op.id]) return prev
                            const copia = { ...prev }
                            delete copia[op.id]
                            return copia
                          })
                        }}
                      >
                        Usar código
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </aside>
        </div>
      )}
    </div>
  )
}
