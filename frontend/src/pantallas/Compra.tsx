import { useEffect, useState } from 'react'
import type { ClienteApi } from '../api/cliente'
import { agentesEjemplo, solicitudEjemplo } from '../api/mocks'
import type { Agente, Candidato, Razon, Solicitud, Veredicto } from '../api/tipos'
import { formatearDinero, parsearMontoACentavos } from '../lib/dinero'
import './Compra.css'

interface PropsCompra {
  api: ClienteApi
  onNavegar: (destino: string) => void
}

function parsearAtributos(texto: string): Record<string, string> {
  const resultado: Record<string, string> = {}
  for (const parte of texto.split(',')) {
    const idx = parte.indexOf(':')
    if (idx === -1) continue
    const clave = parte.slice(0, idx).trim()
    const valor = parte.slice(idx + 1).trim()
    if (clave && valor) {
      resultado[clave] = valor
    }
  }
  return resultado
}

function parsearLista(texto: string): string[] {
  return texto
    .split(',')
    .map((item) => item.trim())
    .filter((item) => item.length > 0)
}

function etiquetaVeredicto(veredicto: Veredicto): { texto: string; clase: string } {
  if (veredicto === 'EJECUTAR') {
    return { texto: 'Compra ejecutada', clase: 'badge badge-ejecutar' }
  }
  if (veredicto === 'PEDIR_APROBACION') {
    return { texto: 'Requiere aprobación', clase: 'badge badge-aprobar' }
  }
  return { texto: 'Compra rechazada', clase: 'badge badge-rechazar' }
}

function IconoEstadoRazon({ cumple }: { cumple: boolean }) {
  return cumple ? (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="razon-icono razon-ok"
      aria-hidden="true"
    >
      <path d="M5 13l4 4L19 7" />
    </svg>
  ) : (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="razon-icono razon-no"
      aria-hidden="true"
    >
      <path d="M18 6 6 18M6 6l12 12" />
    </svg>
  )
}

function ListaRazones({ razones }: { razones: Razon[] }) {
  if (razones.length === 0) return null
  return (
    <ul className="lista-razones">
      {razones.map((razon, idx) => (
        <li key={`${razon.codigo}-${idx}`}>
          <IconoEstadoRazon cumple={razon.cumple} />
          <span>{razon.texto}</span>
        </li>
      ))}
    </ul>
  )
}

function TarjetaCandidato({ candidato, esElegido }: { candidato: Candidato; esElegido: boolean }) {
  return (
    <article className={esElegido ? 'candidato candidato-elegido' : 'candidato'}>
      <div className="candidato-top">
        <div>
          <h3>{candidato.producto.titulo}</h3>
          <p className="candidato-meta">
            {candidato.producto.marca} · {candidato.producto.comercio}
          </p>
        </div>
        <div className="candidato-derecha">
          <span className="monto candidato-precio">
            {formatearDinero(candidato.producto.precio)}
          </span>
          <span className={esElegido ? 'badge badge-ejecutar' : 'badge badge-simulacion'}>
            {candidato.coincidencia} % coincidencia
          </span>
        </div>
      </div>
      <ListaRazones razones={candidato.razones} />
    </article>
  )
}

export function Compra({ api, onNavegar }: PropsCompra) {
  const [agente, setAgente] = useState<Agente | null>(agentesEjemplo[0])
  const [usaBackendReal, setUsaBackendReal] = useState(false)

  const [descripcion, setDescripcion] = useState('Cargador para laptop Lenovo ThinkPad E14')
  const [categoria, setCategoria] = useState('electronica')
  const [presupuesto, setPresupuesto] = useState('45')
  const [atributos, setAtributos] = useState('conector: USB-C, potencia: 65W')
  const [marcasPreferidas, setMarcasPreferidas] = useState('Lenovo')

  const [evaluando, setEvaluando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [resultado, setResultado] = useState<Solicitud | null>(null)

  useEffect(() => {
    let activo = true

    api
      .listarAgentes()
      .then((lista) => {
        if (!activo) return
        setUsaBackendReal(true)
        setAgente(lista[0] ?? null)
      })
      .catch(() => {
        // Sin backend local levantado: usa el agente de ejemplo para pruebas locales.
      })

    return () => {
      activo = false
    }
  }, [api])

  function cargarEjemploCargador() {
    setDescripcion('Cargador para laptop Lenovo ThinkPad E14')
    setCategoria('electronica')
    setPresupuesto('45')
    setAtributos('conector: USB-C, potencia: 65W')
    setMarcasPreferidas('Lenovo')
    setError(null)
  }

  function cargarEjemploSinCupo() {
    setDescripcion('Monitor 4K 27 pulgadas para diseño')
    setCategoria('electronica')
    setPresupuesto('450')
    setAtributos('resolucion: 4K, panel: IPS')
    setMarcasPreferidas('Dell')
    setError(null)
  }

  async function manejarEvaluar(evento: React.FormEvent) {
    evento.preventDefault()
    if (!agente) {
      setError('Primero crea un agente y asígnale cupo para poder evaluar compras.')
      return
    }
    setError(null)

    const centavos = parsearMontoACentavos(presupuesto)
    if (!descripcion.trim()) {
      setError('Describe qué necesitas comprar.')
      return
    }
    if (centavos === null || centavos <= 0) {
      setError('Ingresa un presupuesto máximo válido mayor a cero.')
      return
    }

    const moneda = agente.cupo_disponible.moneda
    const payload = {
      descripcion: descripcion.trim(),
      categoria: categoria.trim() || 'electronica',
      presupuesto_max: { centavos, moneda },
      atributos: parsearAtributos(atributos),
      marcas_preferidas: parsearLista(marcasPreferidas),
    }

    setEvaluando(true)
    try {
      if (usaBackendReal) {
        const resp = await api.solicitarCompra(agente.id, payload)
        setResultado(resp)
      } else if (centavos > agente.cupo_disponible.centavos) {
        setResultado({
          ...payload,
          id: 'sol-rechazada',
          agente_id: agente.id,
          decision: {
            veredicto: 'RECHAZAR',
            elegido: null,
            alternativas: [],
            razones: [
              {
                codigo: 'SUPERA_CUPO',
                texto: `El presupuesto pedido (${formatearDinero(payload.presupuesto_max)}) supera el cupo disponible (${formatearDinero(agente.cupo_disponible)}).`,
                cumple: false,
              },
            ],
            explicacion: `Compra rechazada: el monto pedido supera tu cupo disponible de ${formatearDinero(agente.cupo_disponible)}.`,
          },
          operacion: null,
          movimiento: null,
        })
      } else {
        setResultado({
          ...solicitudEjemplo,
          ...payload,
          agente_id: agente.id,
        })
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo evaluar la solicitud de compra.')
    } finally {
      setEvaluando(false)
    }
  }

  const badgeVeredicto = resultado ? etiquetaVeredicto(resultado.decision.veredicto) : null
  const candidatos: Candidato[] = resultado
    ? [
        ...(resultado.decision.elegido ? [resultado.decision.elegido] : []),
        ...resultado.decision.alternativas,
      ]
    : []

  return (
    <div className="compra">
      <header className="compra-encabezado">
        <div>
          <h1>Pedir compra</h1>
          <p>
            El agente busca en el catálogo, aplica tus reglas y devuelve candidatos con su
            explicación.
          </p>
        </div>

        {agente ? (
          <div className="compra-cupo-pill">
            <span>Cupo disponible</span>
            <strong className="monto">{formatearDinero(agente.cupo_disponible)}</strong>
          </div>
        ) : null}
      </header>

      {agente?.reglas.congelado ? (
        <div className="estado-bloque estado-bloque-error" role="status">
          <h3>Tu agente está congelado</h3>
          <p>Cualquier solicitud será rechazada hasta que lo reactives en la sección Agente.</p>
          <div>
            <button type="button" className="btn btn-sutil" onClick={() => onNavegar('/agente')}>
              Ir a Agente
            </button>
          </div>
        </div>
      ) : null}

      <div className="compra-layout">
        <form className="superficie compra-form" onSubmit={manejarEvaluar}>
          <div className="compra-ejemplos">
            <span className="campo-etiqueta">Ejemplos rápidos:</span>
            <button type="button" className="btn chip-ejemplo" onClick={cargarEjemploCargador}>
              Cargador 65 W
            </button>
            <button type="button" className="btn chip-ejemplo" onClick={cargarEjemploSinCupo}>
              Supera el cupo
            </button>
          </div>

          <label className="campo">
            <span className="campo-etiqueta">Qué necesitas comprar</span>
            <input
              type="text"
              value={descripcion}
              onChange={(e) => setDescripcion(e.target.value)}
              placeholder="Ej. Cargador USB-C 65W para laptop"
              required
            />
          </label>

          <div className="compra-grid-dos">
            <label className="campo">
              <span className="campo-etiqueta">Categoría</span>
              <input
                type="text"
                value={categoria}
                onChange={(e) => setCategoria(e.target.value)}
                placeholder="electronica"
                required
              />
            </label>

            <label className="campo">
              <span className="campo-etiqueta">Presupuesto máximo (USD)</span>
              <input
                type="text"
                inputMode="decimal"
                value={presupuesto}
                onChange={(e) => setPresupuesto(e.target.value)}
                placeholder="45,00"
                required
              />
            </label>
          </div>

          <label className="campo">
            <span className="campo-etiqueta">Requisitos clave (clave: valor)</span>
            <input
              type="text"
              value={atributos}
              onChange={(e) => setAtributos(e.target.value)}
              placeholder="conector: USB-C, potencia: 65W"
            />
          </label>

          <label className="campo">
            <span className="campo-etiqueta">Marcas preferidas</span>
            <input
              type="text"
              value={marcasPreferidas}
              onChange={(e) => setMarcasPreferidas(e.target.value)}
              placeholder="Lenovo, Anker"
            />
          </label>

          {error ? (
            <div className="estado-bloque estado-bloque-error" role="alert">
              <p>{error}</p>
            </div>
          ) : null}

          <div className="compra-acciones">
            <button type="submit" className="btn btn-primario" disabled={evaluando}>
              {evaluando ? 'Evaluando opciones...' : 'Evaluar compra'}
            </button>
          </div>
        </form>

        <section className="superficie compra-resultado" aria-live="polite">
          {!resultado ? (
            <div className="resultado-vacio">
              <h2>Resultado del embudo</h2>
              <p>
                Envía una solicitud para ver los productos evaluados, el porcentaje de coincidencia,
                las reglas aplicadas y el veredicto del motor.
              </p>
            </div>
          ) : (
            <div className="resultado-contenido">
              <div className="resultado-cabecera">
                <h2>Veredicto</h2>
                {badgeVeredicto ? (
                  <span className={badgeVeredicto.clase}>{badgeVeredicto.texto}</span>
                ) : null}
              </div>

              <p className="resultado-explicacion">{resultado.decision.explicacion}</p>

              <ListaRazones razones={resultado.decision.razones} />

              <div className="resultado-cta">
                {resultado.decision.veredicto === 'PEDIR_APROBACION' ? (
                  <button
                    type="button"
                    className="btn btn-primario"
                    onClick={() => onNavegar('/bandeja')}
                  >
                    Ir a Bandeja para aprobar
                  </button>
                ) : null}

                {resultado.decision.veredicto === 'EJECUTAR' ? (
                  <button
                    type="button"
                    className="btn btn-primario"
                    onClick={() => onNavegar('/historial')}
                  >
                    Ver compra en Historial
                  </button>
                ) : null}

                {resultado.decision.veredicto === 'RECHAZAR' ? (
                  <button
                    type="button"
                    className="btn btn-sutil"
                    onClick={() => onNavegar('/agente')}
                  >
                    Revisar cupo y reglas
                  </button>
                ) : null}
              </div>

              {candidatos.length > 0 ? (
                <div className="candidatos-bloque">
                  <h3>Candidatos evaluados ({candidatos.length})</h3>
                  <div className="candidatos-lista">
                    {candidatos.map((cand, idx) => (
                      <TarjetaCandidato
                        key={cand.producto.id}
                        candidato={cand}
                        esElegido={idx === 0 && resultado.decision.elegido !== null}
                      />
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
