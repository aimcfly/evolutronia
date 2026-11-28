// Pantalla de inicio: el mapa de la plata del mes.
// De dónde entró, a qué alcancía fue, en qué terminó y quién la movió (color).
import { useEffect, useMemo, useState } from 'react'
import { formatearDinero } from '../lib/dinero'
import { calcularLayout, rutaCinta } from './layout'
import type { CintaLayout } from './layout'
import type { Actor, MapaPlata, Tramo } from './tipos'
import './mapa.css'

const MEDIDAS = { ancho: 860, alto: 420, anchoNodo: 12, separacion: 14 }
const MARGEN = { izq: 200, der: 250, arriba: 8, abajo: 8 }

const ACTORES: Record<Actor, { texto: string; clase: string }> = {
  PERSONA: { texto: 'Ingresos', clase: 'actor-persona' },
  REPARTO: { texto: 'Reparto que aprobaste', clase: 'actor-persona' },
  AGENTE_CON_APROBACION: { texto: 'Agente, con tu aprobación', clase: 'actor-aprobado' },
  AGENTE_AUTORIZACION_PREVIA: { texto: 'Agente, con autorización previa', clase: 'actor-previo' },
  SIN_MOVER: { texto: 'Sigue guardado', clase: 'actor-quieto' },
}

const LEYENDA: Actor[] = [
  'REPARTO',
  'AGENTE_CON_APROBACION',
  'AGENTE_AUTORIZACION_PREVIA',
  'SIN_MOVER',
]

function etiqueta(id: string): string {
  if (id.endsWith(' · sin usar'))
    return `Queda en ${etiqueta(id.replace(' · sin usar', '')).toLowerCase()}`
  if (id.startsWith('agente:')) return 'Cupo del agente'
  return id.charAt(0).toUpperCase() + id.slice(1)
}

function describir(t: Tramo): string {
  return `${etiqueta(t.origen)} → ${etiqueta(t.destino)}: ${formatearDinero(t.monto)} (${t.porcentaje} %)`
}

interface Props {
  datos: MapaPlata
  onTramo?: (tramo: Tramo) => void
}

export function MapaDeLaPlata({ datos, onTramo }: Props) {
  const [activa, setActiva] = useState<CintaLayout | null>(null)
  const [comoTabla, setComoTabla] = useState(false)
  const layout = useMemo(() => calcularLayout(datos.tramos, MEDIDAS), [datos])
  const ultima = Math.max(0, ...layout.nodos.map((n) => n.columna))

  if (datos.tramos.length === 0) {
    return (
      <section className="mapa-plata">
        <p className="mapa-vacio">
          Todavía no entró plata este mes. Registra un ingreso para ver tu mapa.
        </p>
      </section>
    )
  }

  const anchoTotal = MEDIDAS.ancho + MARGEN.izq + MARGEN.der
  const altoTotal = MEDIDAS.alto + MARGEN.arriba + MARGEN.abajo

  return (
    <section className="mapa-plata" aria-labelledby="mapa-titulo">
      <header className="mapa-cabecera">
        <div>
          <h2 id="mapa-titulo">Mapa de la plata</h2>
          <p className="mapa-sub">
            Entraron <strong>{formatearDinero(datos.total)}</strong> este mes. El color dice quién
            movió cada tramo.
          </p>
        </div>
        <button type="button" className="mapa-boton" onClick={() => setComoTabla((v) => !v)}>
          {comoTabla ? 'Ver como mapa' : 'Ver como tabla'}
        </button>
      </header>

      <ul className="mapa-leyenda">
        {LEYENDA.map((a) => (
          <li key={a}>
            <span className={`mapa-muestra ${ACTORES[a].clase}`} aria-hidden="true" />
            {ACTORES[a].texto}
          </li>
        ))}
      </ul>

      {comoTabla ? (
        <TablaTramos tramos={datos.tramos} onTramo={onTramo} />
      ) : (
        <div className="mapa-lienzo">
          <svg
            viewBox={`0 0 ${anchoTotal} ${altoTotal}`}
            role="img"
            aria-label={`Mapa de la plata: ${formatearDinero(datos.total)} en ${layout.cintas.length} tramos`}
          >
            <g transform={`translate(${MARGEN.izq},${MARGEN.arriba})`}>
              {layout.cintas.map((c) => (
                <path
                  key={`${c.tramo.origen}→${c.tramo.destino}`}
                  d={rutaCinta(c)}
                  className={`mapa-cinta ${ACTORES[c.actor].clase}${activa === c ? ' activa' : ''}`}
                  onMouseEnter={() => setActiva(c)}
                  onMouseLeave={() => setActiva(null)}
                  onClick={() => onTramo?.(c.tramo)}
                >
                  <title>{describir(c.tramo)}</title>
                </path>
              ))}
              {layout.nodos.map((n) => {
                const izquierda = n.columna === 0
                const visible = izquierda || n.columna === ultima || n.alto > 18
                const monto = formatearDinero({ centavos: n.centavos, moneda: datos.total.moneda })
                return (
                  <g key={n.id}>
                    <rect
                      className="mapa-nodo"
                      x={n.x}
                      y={n.y}
                      width={MEDIDAS.anchoNodo}
                      height={n.alto}
                      rx={3}
                    />
                    {visible && (
                      <text
                        className="mapa-etiqueta"
                        x={izquierda ? n.x - 8 : n.x + MEDIDAS.anchoNodo + 8}
                        y={n.y + n.alto / 2}
                        dy="0.35em"
                        textAnchor={izquierda ? 'end' : 'start'}
                      >
                        {etiqueta(n.id)}
                        <tspan className="mapa-monto"> {monto}</tspan>
                      </text>
                    )}
                  </g>
                )
              })}
            </g>
          </svg>
          <p className="mapa-detalle" aria-live="polite">
            {activa
              ? `${describir(activa.tramo)} · ${ACTORES[activa.actor].texto}`
              : 'Pasa el cursor por un tramo para ver el detalle; tócalo para ver sus movimientos.'}
          </p>
        </div>
      )}
    </section>
  )
}

function TablaTramos({ tramos, onTramo }: { tramos: Tramo[]; onTramo?: (t: Tramo) => void }) {
  return (
    <table className="mapa-tabla">
      <thead>
        <tr>
          <th scope="col">Desde</th>
          <th scope="col">Hacia</th>
          <th scope="col">Monto</th>
          <th scope="col">%</th>
          <th scope="col">Quién</th>
        </tr>
      </thead>
      <tbody>
        {tramos.map((t) => (
          <tr key={`${t.origen}→${t.destino}`} onClick={() => onTramo?.(t)}>
            <td>{etiqueta(t.origen)}</td>
            <td>{etiqueta(t.destino)}</td>
            <td className="num">{formatearDinero(t.monto)}</td>
            <td className="num">{t.porcentaje}</td>
            <td>{ACTORES[t.actor].texto}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

// Versión conectada al back: GET /api/finanzas/mapa.
export function MapaDeLaPlataConectado({ onTramo }: { onTramo?: (tramo: Tramo) => void }) {
  const [datos, setDatos] = useState<MapaPlata | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    let vigente = true
    fetch('/api/finanzas/mapa')
      .then((r) => {
        if (!r.ok) throw new Error(String(r.status))
        return r.json() as Promise<MapaPlata>
      })
      .then((d) => {
        if (vigente) setDatos(d)
      })
      .catch(() => {
        if (vigente) setError(true)
      })
    return () => {
      vigente = false
    }
  }, [])

  if (error)
    return <p className="mapa-vacio">No pudimos cargar el mapa. Intenta de nuevo en un momento.</p>
  if (!datos) return <p className="mapa-vacio">Cargando el mapa…</p>
  return <MapaDeLaPlata datos={datos} onTramo={onTramo} />
}
