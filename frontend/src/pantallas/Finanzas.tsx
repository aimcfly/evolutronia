import { useEffect, useState } from 'react'
import type { ClienteApi } from '../api/cliente'
import { finanzasEjemplo } from '../api/mocks'
import type {
  AporteReparto,
  Finanzas as FinanzasTipo,
  PropuestaReparto,
  ReglaReparto,
  TipoAporte,
} from '../api/tipos'
import { formatearDinero, parsearMontoACentavos } from '../lib/dinero'
import './Finanzas.css'

interface PropsFinanzas {
  api: ClienteApi
  onNavegar: (destino: string) => void
  onNuevoPendiente: () => void
}

interface FilaRegla {
  id: string
  alcancia: string
  tipo: TipoAporte
  valorTexto: string
  moneda: string
}

function centavosATexto(centavos: number): string {
  const entero = Math.trunc(centavos / 100)
  const resto = centavos % 100
  return resto === 0 ? String(entero) : `${entero},${String(resto).padStart(2, '0')}`
}

function reglasAFilas(reglas: ReglaReparto[]): FilaRegla[] {
  return reglas.map((regla, idx) => ({
    id: `${regla.alcancia}-${idx}`,
    alcancia: regla.alcancia,
    tipo: regla.tipo,
    valorTexto: regla.tipo === 'FIJO' ? centavosATexto(regla.valor) : String(regla.valor),
    moneda: regla.moneda ?? '',
  }))
}

function nombreAlcancia(nombre: string): string {
  if (nombre.startsWith('agente:')) return 'Cupo del agente'
  return nombre.charAt(0).toUpperCase() + nombre.slice(1)
}

const PALETA_DONA = ['#2ef2b3', '#38bdf8', '#ffc547', '#fb923c', '#a1a1aa']

function colorAlcancia(nombre: string, indice: number): string {
  if (nombre.startsWith('agente:')) return '#8466ff'
  return PALETA_DONA[indice % PALETA_DONA.length]
}

interface SegmentoDona {
  nombre: string
  etiqueta: string
  saldo: { centavos: number; moneda: string }
  porcentaje: number
  color: string
  largo: number
  offset: number
}

function DonaAlcancias({
  alcancias,
  totalCentavos,
  moneda,
}: {
  alcancias: FinanzasTipo['alcancias']
  totalCentavos: number
  moneda: string
}) {
  const [activa, setActiva] = useState<string | null>(null)

  const radio = 78
  const circunferencia = 2 * Math.PI * radio
  const separacion = alcancias.length > 1 ? 4 : 0

  const segmentos: SegmentoDona[] = []
  let acumulado = 0
  for (let i = 0; i < alcancias.length; i += 1) {
    const item = alcancias[i]
    const fraccion = totalCentavos > 0 ? item.saldo.centavos / totalCentavos : 0
    const arco = fraccion * circunferencia
    segmentos.push({
      nombre: item.nombre,
      etiqueta: nombreAlcancia(item.nombre),
      saldo: item.saldo,
      porcentaje: totalCentavos > 0 ? Math.round(fraccion * 100) : 0,
      color: colorAlcancia(item.nombre, i),
      largo: Math.max(0, arco - separacion),
      offset: -acumulado,
    })
    acumulado += arco
  }

  const seleccion = segmentos.find((s) => s.nombre === activa) ?? null

  return (
    <div className="dona-contenedor">
      <div className="dona-grafico">
        <svg
          viewBox="0 0 210 210"
          role="img"
          aria-label={`Distribución de ${formatearDinero({ centavos: totalCentavos, moneda })} en alcancías`}
        >
          <circle cx="105" cy="105" r={radio} className="dona-pista" />
          <g transform="rotate(-90 105 105)">
            {segmentos.map((seg) => (
              <circle
                key={seg.nombre}
                cx="105"
                cy="105"
                r={radio}
                fill="none"
                stroke={seg.color}
                strokeWidth={activa === seg.nombre ? 24 : 20}
                strokeDasharray={`${seg.largo} ${circunferencia}`}
                strokeDashoffset={seg.offset}
                opacity={activa && activa !== seg.nombre ? 0.35 : 1}
                className="dona-segmento"
                onMouseEnter={() => setActiva(seg.nombre)}
                onMouseLeave={() => setActiva(null)}
              />
            ))}
          </g>
        </svg>

        <div className="dona-centro">
          <span className="dona-centro-etiqueta">
            {seleccion ? seleccion.etiqueta : 'En alcancías'}
          </span>
          <strong className="monto dona-centro-monto">
            {seleccion
              ? formatearDinero(seleccion.saldo)
              : formatearDinero({ centavos: totalCentavos, moneda })}
          </strong>
          {seleccion ? <span className="dona-centro-pct">{seleccion.porcentaje} %</span> : null}
        </div>
      </div>

      <ul className="dona-leyenda">
        {segmentos.map((seg) => (
          <li
            key={seg.nombre}
            className={
              activa === seg.nombre ? 'dona-leyenda-item dona-activa' : 'dona-leyenda-item'
            }
            onMouseEnter={() => setActiva(seg.nombre)}
            onMouseLeave={() => setActiva(null)}
          >
            <span className="dona-leyenda-izq">
              <i style={{ background: seg.color }} />
              <span>{seg.etiqueta}</span>
            </span>
            <span className="dona-leyenda-der">
              <span className="dona-pct">{seg.porcentaje} %</span>
              <span className="monto">{formatearDinero(seg.saldo)}</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function simularPropuestaLocal(
  montoCentavos: number,
  moneda: string,
  reglas: ReglaReparto[],
  concepto: string,
): PropuestaReparto {
  let restante = montoCentavos
  const aportes: AporteReparto[] = reglas.map((regla) => {
    const pedido =
      regla.tipo === 'FIJO' ? regla.valor : Math.trunc((montoCentavos * regla.valor) / 100)
    const asignado = Math.min(pedido, restante)
    restante -= asignado
    const cumple = asignado === pedido
    return {
      alcancia: regla.alcancia,
      pedido: { centavos: pedido, moneda },
      asignado: { centavos: asignado, moneda },
      razon: {
        codigo: cumple ? 'CUBIERTO' : 'PARCIAL',
        texto: cumple
          ? 'Cubierto completo según tu prioridad.'
          : 'Cubierto parcialmente con el saldo restante del ingreso.',
        cumple,
      },
      moneda_destino: regla.moneda ?? null,
    }
  })

  return {
    ingreso: { centavos: montoCentavos, moneda },
    aportes,
    libre: { centavos: restante, moneda },
    explicacion: `Propuesta lista para "${concepto}": quedan ${formatearDinero({ centavos: restante, moneda })} libres tras cubrir tus alcancías por prioridad.`,
    operacion: {
      id: `op-rep-${Date.now()}`,
      tipo: 'REPARTO',
      resumen: `Repartir ingreso "${concepto}" por ${formatearDinero({ centavos: montoCentavos, moneda })}`,
      monto: { centavos: montoCentavos, moneda },
      estado: 'PENDIENTE',
      vence_en: new Date(Date.now() + 15 * 60_000).toISOString(),
      codigo_demo: '731042',
    },
  }
}

export function Finanzas({ api, onNavegar, onNuevoPendiente }: PropsFinanzas) {
  const [finanzas, setFinanzas] = useState<FinanzasTipo>(finanzasEjemplo)
  const [usaBackendReal, setUsaBackendReal] = useState(false)

  const [concepto, setConcepto] = useState('Pago cliente de Chile')
  const [montoIngreso, setMontoIngreso] = useState('600')
  const [enviandoIngreso, setEnviandoIngreso] = useState(false)
  const [errorIngreso, setErrorIngreso] = useState<string | null>(null)
  const [propuesta, setPropuesta] = useState<PropuestaReparto | null>(null)

  const [filas, setFilas] = useState<FilaRegla[]>(() => reglasAFilas(finanzasEjemplo.plan.reglas))
  const [guardandoPlan, setGuardandoPlan] = useState(false)
  const [avisoPlan, setAvisoPlan] = useState<{ tipo: 'ok' | 'error'; texto: string } | null>(null)

  useEffect(() => {
    let activo = true

    api
      .obtenerFinanzas()
      .then((resp) => {
        if (!activo) return
        setUsaBackendReal(true)
        setFinanzas(resp)
        setFilas(reglasAFilas(resp.plan.reglas))
      })
      .catch(() => {
        // Sin backend local levantado: usa finanzasEjemplo derivado de MAPA_DEMO_COMPLETO.
      })

    return () => {
      activo = false
    }
  }, [api])

  async function manejarRegistrarIngreso(evento: React.FormEvent) {
    evento.preventDefault()
    setErrorIngreso(null)

    const centavos = parsearMontoACentavos(montoIngreso)
    if (!concepto.trim()) {
      setErrorIngreso('Escribe un concepto para identificar el ingreso.')
      return
    }
    if (centavos === null || centavos <= 0) {
      setErrorIngreso('Ingresa un monto válido mayor a cero.')
      return
    }

    const moneda = finanzas.libre.moneda
    setEnviandoIngreso(true)
    try {
      if (usaBackendReal) {
        const resp = await api.registrarIngreso({
          monto: { centavos, moneda },
          concepto: concepto.trim(),
        })
        setPropuesta(resp)
      } else {
        setPropuesta(simularPropuestaLocal(centavos, moneda, finanzas.plan.reglas, concepto.trim()))
      }
      onNuevoPendiente()
    } catch (err) {
      setErrorIngreso(
        err instanceof Error ? err.message : 'No se pudo generar la propuesta de reparto.',
      )
    } finally {
      setEnviandoIngreso(false)
    }
  }

  function moverFila(indice: number, delta: -1 | 1) {
    const destino = indice + delta
    if (destino < 0 || destino >= filas.length) return
    setFilas((prev) => {
      const copia = [...prev]
      const [item] = copia.splice(indice, 1)
      copia.splice(destino, 0, item)
      return copia
    })
    setAvisoPlan(null)
  }

  function actualizarFila(indice: number, cambios: Partial<FilaRegla>) {
    setFilas((prev) => prev.map((fila, idx) => (idx === indice ? { ...fila, ...cambios } : fila)))
    setAvisoPlan(null)
  }

  function eliminarFila(indice: number) {
    setFilas((prev) => prev.filter((_, idx) => idx !== indice))
    setAvisoPlan(null)
  }

  function agregarFila() {
    setFilas((prev) => [
      ...prev,
      {
        id: `nueva-${Date.now()}`,
        alcancia: '',
        tipo: 'PORCENTAJE',
        valorTexto: '10',
        moneda: '',
      },
    ])
    setAvisoPlan(null)
  }

  async function manejarGuardarPlan(evento: React.FormEvent) {
    evento.preventDefault()
    setAvisoPlan(null)

    const reglas: ReglaReparto[] = []
    let sumaPorcentajes = 0

    for (const fila of filas) {
      const nombre = fila.alcancia.trim()
      if (!nombre) {
        setAvisoPlan({ tipo: 'error', texto: 'Todas las reglas deben tener nombre de alcancía.' })
        return
      }
      if (fila.tipo === 'FIJO') {
        const centavos = parsearMontoACentavos(fila.valorTexto)
        if (centavos === null || centavos <= 0) {
          setAvisoPlan({
            tipo: 'error',
            texto: `Ingresa un monto fijo válido para "${nombre}".`,
          })
          return
        }
        reglas.push({
          alcancia: nombre,
          tipo: 'FIJO',
          valor: centavos,
          moneda: fila.moneda.trim() || null,
        })
      } else {
        const pct = Number.parseInt(fila.valorTexto.trim(), 10)
        if (!Number.isInteger(pct) || pct < 0 || pct > 100) {
          setAvisoPlan({
            tipo: 'error',
            texto: `El porcentaje de "${nombre}" debe ser un entero entre 0 y 100.`,
          })
          return
        }
        sumaPorcentajes += pct
        reglas.push({
          alcancia: nombre,
          tipo: 'PORCENTAJE',
          valor: pct,
          moneda: fila.moneda.trim() || null,
        })
      }
    }

    if (sumaPorcentajes > 100) {
      setAvisoPlan({
        tipo: 'error',
        texto: `La suma de porcentajes (${sumaPorcentajes} %) no puede superar el 100 %.`,
      })
      return
    }

    setGuardandoPlan(true)
    try {
      if (usaBackendReal) {
        const actualizado = await api.guardarPlanReparto({ reglas })
        setFinanzas(actualizado)
        setFilas(reglasAFilas(actualizado.plan.reglas))
      } else {
        setFinanzas({ ...finanzas, plan: { reglas } })
      }
      setAvisoPlan({ tipo: 'ok', texto: 'Plan de reparto guardado por orden de prioridad.' })
    } catch (err) {
      setAvisoPlan({
        tipo: 'error',
        texto: err instanceof Error ? err.message : 'No se pudo guardar el plan de reparto.',
      })
    } finally {
      setGuardandoPlan(false)
    }
  }

  const totalAlcancias = finanzas.alcancias.reduce((acc, a) => acc + a.saldo.centavos, 0)
  const alertas = finanzas.alertas ?? []

  return (
    <div className="finanzas">
      <header className="finanzas-encabezado">
        <div>
          <h1>Finanzas</h1>
          <p>
            Organiza tus alcancías en Belo, define tu plan de reparto por prioridad y registra cada
            nuevo ingreso.
          </p>
        </div>
      </header>

      {alertas.length > 0 ? (
        <div className="estado-bloque finanzas-alerta" role="status">
          <h3>Avisos del mes</h3>
          <ul className="lista-alertas">
            {alertas.map((alerta) => (
              <li key={alerta.codigo}>{alerta.texto}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <section className="finanzas-metricas" aria-label="Situación financiera del mes">
        <div className="superficie metrica-card">
          <span className="campo-etiqueta">Ingresos del mes</span>
          <span className="monto metrica-valor">{formatearDinero(finanzas.ingresos_del_mes)}</span>
        </div>
        <div className="superficie metrica-card">
          <span className="campo-etiqueta">Obligaciones reservadas</span>
          <span className="monto metrica-valor">
            {formatearDinero(finanzas.obligaciones_reservadas)}
          </span>
        </div>
        <div className="superficie metrica-card">
          <span className="campo-etiqueta">Gastado en el mes</span>
          <span className="monto metrica-valor">{formatearDinero(finanzas.gastado_en_el_mes)}</span>
        </div>
        <div className="superficie metrica-card">
          <span className="campo-etiqueta">Saldo libre</span>
          <span className="monto metrica-valor metrica-destacada">
            {formatearDinero(finanzas.libre)}
          </span>
        </div>
      </section>

      <div className="finanzas-grid">
        <section className="superficie bloque-ingreso">
          <div className="bloque-titulo">
            <h2>Registrar ingreso</h2>
            <p className="campo-ayuda">
              El agente propone cómo dividirlo según tu plan; no mueve dinero hasta que apruebes con
              código.
            </p>
          </div>

          <div className="ingreso-ejemplos">
            <button
              type="button"
              className="btn chip-ejemplo"
              onClick={() => {
                setConcepto('Pago cliente de Chile')
                setMontoIngreso('600')
                setErrorIngreso(null)
              }}
            >
              Cliente de Chile · US$ 600
            </button>
            <button
              type="button"
              className="btn chip-ejemplo"
              onClick={() => {
                setConcepto('Retiro PayPal')
                setMontoIngreso('350')
                setErrorIngreso(null)
              }}
            >
              PayPal · US$ 350
            </button>
          </div>

          <form className="ingreso-form" onSubmit={manejarRegistrarIngreso}>
            <label className="campo">
              <span className="campo-etiqueta">Concepto</span>
              <input
                type="text"
                value={concepto}
                onChange={(e) => setConcepto(e.target.value)}
                placeholder="Ej. Pago cliente de Chile"
                required
              />
            </label>

            <div className="ingreso-fila">
              <label className="campo-crece">
                <span className="campo-etiqueta">Monto (USD)</span>
                <input
                  type="text"
                  inputMode="decimal"
                  value={montoIngreso}
                  onChange={(e) => setMontoIngreso(e.target.value)}
                  placeholder="600,00"
                  required
                />
              </label>
              <button type="submit" className="btn btn-primario" disabled={enviandoIngreso}>
                {enviandoIngreso ? 'Calculando...' : 'Proponer reparto'}
              </button>
            </div>
          </form>

          {errorIngreso ? (
            <div className="estado-bloque estado-bloque-error" role="alert">
              <p>{errorIngreso}</p>
            </div>
          ) : null}

          {propuesta ? (
            <div className="propuesta-box" aria-live="polite">
              <div className="propuesta-top">
                <h3>Propuesta de reparto</h3>
                <span className="badge badge-aprobar">Pendiente de código</span>
              </div>
              <p className="propuesta-explicacion">{propuesta.explicacion}</p>

              <ul className="propuesta-lista">
                {propuesta.aportes.map((aporte) => (
                  <li key={aporte.alcancia}>
                    <div>
                      <strong>{nombreAlcancia(aporte.alcancia)}</strong>
                      <span>{aporte.razon.texto}</span>
                    </div>
                    <span className="monto">{formatearDinero(aporte.asignado)}</span>
                  </li>
                ))}
                <li className="propuesta-libre">
                  <div>
                    <strong>Saldo libre</strong>
                    <span>Queda disponible en tu cuenta principal.</span>
                  </div>
                  <span className="monto">{formatearDinero(propuesta.libre)}</span>
                </li>
              </ul>

              <div>
                <button
                  type="button"
                  className="btn btn-primario"
                  onClick={() => onNavegar('/bandeja')}
                >
                  Ir a Bandeja para aprobar
                </button>
              </div>
            </div>
          ) : null}
        </section>

        <form className="superficie bloque-plan" onSubmit={manejarGuardarPlan}>
          <div className="plan-cabecera">
            <div>
              <h2>Plan de reparto por prioridad</h2>
              <p className="campo-ayuda">
                Si un ingreso no alcanza para todo, se cubren las alcancías de arriba hacia abajo.
              </p>
            </div>
            <button type="button" className="btn btn-sutil" onClick={agregarFila}>
              Agregar regla
            </button>
          </div>

          {avisoPlan ? (
            <div
              className={
                avisoPlan.tipo === 'error'
                  ? 'estado-bloque estado-bloque-error'
                  : 'estado-bloque estado-bloque-ok'
              }
              role={avisoPlan.tipo === 'error' ? 'alert' : 'status'}
            >
              <p>{avisoPlan.texto}</p>
            </div>
          ) : null}

          <div className="plan-lista">
            {filas.map((fila, idx) => (
              <div key={fila.id} className="plan-fila">
                <span className="plan-orden" aria-label={`Prioridad ${idx + 1}`}>
                  {idx + 1}
                </span>

                {fila.alcancia.startsWith('agente:') ? (
                  // El cupo del agente se identifica por su id: se muestra con su nombre y no se edita.
                  <input
                    type="text"
                    aria-label="Nombre de alcancía"
                    value={nombreAlcancia(fila.alcancia)}
                    readOnly
                  />
                ) : (
                  <input
                    type="text"
                    aria-label="Nombre de alcancía"
                    value={fila.alcancia}
                    onChange={(e) => actualizarFila(idx, { alcancia: e.target.value })}
                    placeholder="alquiler"
                  />
                )}

                <select
                  aria-label="Tipo de aporte"
                  value={fila.tipo}
                  onChange={(e) => actualizarFila(idx, { tipo: e.target.value as TipoAporte })}
                >
                  <option value="FIJO">Fijo (USD)</option>
                  <option value="PORCENTAJE">Porcentaje (%)</option>
                </select>

                <input
                  className="plan-valor"
                  type="text"
                  inputMode="decimal"
                  aria-label={fila.tipo === 'FIJO' ? 'Monto fijo en dólares' : 'Porcentaje'}
                  value={fila.valorTexto}
                  onChange={(e) => actualizarFila(idx, { valorTexto: e.target.value })}
                  placeholder={fila.tipo === 'FIJO' ? '500' : '15'}
                />

                <div className="plan-fila-acciones">
                  <button
                    type="button"
                    className="btn btn-sutil btn-icono"
                    aria-label={`Subir prioridad de ${fila.alcancia || 'regla'}`}
                    disabled={idx === 0}
                    onClick={() => moverFila(idx, -1)}
                  >
                    <svg
                      width="15"
                      height="15"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      aria-hidden="true"
                    >
                      <path d="m18 15-6-6-6 6" />
                    </svg>
                  </button>
                  <button
                    type="button"
                    className="btn btn-sutil btn-icono"
                    aria-label={`Bajar prioridad de ${fila.alcancia || 'regla'}`}
                    disabled={idx === filas.length - 1}
                    onClick={() => moverFila(idx, 1)}
                  >
                    <svg
                      width="15"
                      height="15"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      aria-hidden="true"
                    >
                      <path d="m6 9 6 6 6-6" />
                    </svg>
                  </button>
                  <button
                    type="button"
                    className="btn btn-sutil btn-compacto"
                    onClick={() => eliminarFila(idx)}
                  >
                    Quitar
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="plan-pie">
            <button type="submit" className="btn btn-primario" disabled={guardandoPlan}>
              {guardandoPlan ? 'Guardando...' : 'Guardar plan'}
            </button>
          </div>
        </form>
      </div>

      <section className="superficie bloque-alcancias">
        <h2>Alcancías en Belo</h2>
        {finanzas.alcancias.length === 0 ? (
          <p className="campo-ayuda">
            Todavía no tienes alcancías con saldo. Registra tu primer ingreso para repartirlo.
          </p>
        ) : (
          <DonaAlcancias
            alcancias={finanzas.alcancias}
            totalCentavos={totalAlcancias}
            moneda={finanzas.libre.moneda}
          />
        )}
      </section>
    </div>
  )
}
