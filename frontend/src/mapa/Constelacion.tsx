// Pantalla de inicio: la «Constelación» de la plata del mes, con la identidad de Belo.
// Columnas alineadas: de dónde entró → el mes → alcancías → en qué se gastó.
import { useEffect, useMemo, useState } from 'react'
import { formatearDinero } from '../lib/dinero'
import { CENTRO, calcularConstelacion, resumir, rutaTrazo } from './disposicion'
import type { Estrella } from './disposicion'
import type { Actor, MapaPlata, Tramo } from './tipos'
import './constelacion.css'

const ANCHO = 940
const ALTO = 560
const LIENZO = { columnasX: [180, 380, 560, 760], arriba: 30, alto: ALTO - 60 }

const TONO: Record<Actor, string> = {
  PERSONA: 'cn-neutro',
  REPARTO: 'cn-menta',
  AGENTE_CON_APROBACION: 'cn-violeta',
  AGENTE_AUTORIZACION_PREVIA: 'cn-ambar',
  SIN_MOVER: 'cn-apagado',
}

function nombre(id: string): string {
  if (id === CENTRO) return 'Tu mes'
  if (id.startsWith('agente:')) return 'Cupo del agente'
  return id.charAt(0).toUpperCase() + id.slice(1)
}

function tono(e: Estrella): string {
  if (e.id === CENTRO) return 'cn-centro'
  if (e.columna === 0) return 'cn-neutro'
  return TONO[e.actor]
}

interface Props {
  datos: MapaPlata
  onTramo?: (tramo: Tramo) => void
  /** false cuando la pantalla ya tiene su propio título (evita repetirlo). */
  conTitulo?: boolean
}

export function Constelacion({ datos, onTramo, conTitulo = true }: Props) {
  const c = useMemo(() => calcularConstelacion(datos.tramos, LIENZO), [datos])
  const r = useMemo(() => resumir(datos.tramos), [datos])
  const [foco, setFoco] = useState<string | null>(null)
  const moneda = datos.total.moneda

  const enFoco = (a: string, b: string) => foco === null || foco === a || foco === b

  if (c.estrellas.length === 0) {
    return (
      <section className="cn">
        <p className="cn-vacio">
          Todavía no entró plata este mes. Registra un ingreso para ver tu mapa.
        </p>
      </section>
    )
  }

  return (
    <section
      className="cn"
      aria-labelledby={conTitulo ? 'cn-titulo' : undefined}
      aria-label={conTitulo ? undefined : 'Mapa de la plata del mes'}
    >
      <header className="cn-cabecera">
        {conTitulo && <h2 id="cn-titulo">Tu plata este mes</h2>}
        <p>
          Entraron {formatearDinero(datos.total)}. Cada punto es un lugar por donde pasó; su tamaño
          es cuánto.
        </p>
      </header>

      <div className="cn-cuerpo">
        <div className="cn-mapa">
          <p className="cn-desliza">Desliza para ver todo el mapa.</p>
          <svg viewBox={`0 0 ${ANCHO} ${ALTO}`} role="img" aria-label="Mapa de la plata del mes">
            {c.trazos.map((t) => (
              <path
                key={`${t.desde.id}→${t.hasta.id}`}
                d={rutaTrazo(t)}
                className={`cn-trazo ${tono(t.hasta)}${enFoco(t.desde.id, t.hasta.id) ? '' : ' cn-tenue'}`}
                onClick={() => onTramo?.(t.tramo)}
              >
                <title>{`${nombre(t.desde.id)} → ${nombre(t.hasta.id)}: ${formatearDinero(t.tramo.monto)} (${t.tramo.porcentaje} %)`}</title>
              </path>
            ))}
            {c.estrellas.map((e) => {
              const izquierda = e.columna === 0
              const tx = izquierda ? e.x - e.radio - 12 : e.x + e.radio + 12
              const ancla = izquierda ? 'end' : 'start'
              const centro = e.id === CENTRO
              const arriba = e.columna === 2
              return (
                <g
                  key={e.id}
                  className={`cn-estrella ${tono(e)}${foco && foco !== e.id ? ' cn-tenue' : ''}`}
                  onMouseEnter={() => setFoco(e.id)}
                  onMouseLeave={() => setFoco(null)}
                >
                  <circle cx={e.x} cy={e.y} r={e.radio + 6} className="cn-aro" />
                  <circle cx={e.x} cy={e.y} r={e.radio} className="cn-punto" />
                  <text
                    x={centro || arriba ? e.x : tx}
                    y={centro ? e.y + e.radio + 24 : arriba ? e.y - e.radio - 12 : e.y - 3}
                    textAnchor={centro || arriba ? 'middle' : ancla}
                    className="cn-nombre"
                  >
                    {nombre(e.id)}
                  </text>
                  <text
                    x={centro || arriba ? e.x : tx}
                    y={centro ? e.y + e.radio + 42 : arriba ? e.y + e.radio + 20 : e.y + 15}
                    textAnchor={centro || arriba ? 'middle' : ancla}
                    className="cn-cifra"
                  >
                    {formatearDinero({ centavos: e.centavos, moneda })}
                    {centro ? '' : `, ${e.porcentaje} %`}
                  </text>
                </g>
              )
            })}
          </svg>
          <ul className="cn-leyenda">
            <li>
              <span className="cn-muestra cn-menta" />
              Alcancías del reparto
            </li>
            <li>
              <span className="cn-muestra cn-violeta" />
              Compra que aprobaste
            </li>
            <li>
              <span className="cn-muestra cn-ambar" />
              Compra con autorización previa
            </li>
            <li>
              <span className="cn-muestra cn-neutro" />
              Ingresos y gastos tuyos
            </li>
            <li>
              <span className="cn-muestra cn-apagado" />
              Libre
            </li>
          </ul>
        </div>

        <aside className="cn-panel" aria-label="Lo que hizo tu agente">
          <h3>Lo que hizo tu agente</h3>
          <div className="cn-dato">
            <strong>{r.compras} compras</strong>
            <span>
              {r.aprobadas} las aprobaste tú y {r.previas} entraron con autorización previa.
            </span>
          </div>
          <div className="cn-dato">
            <strong>{r.cupoUsadoPct} % del cupo</strong>
            <span>
              usado. Le quedan {formatearDinero({ centavos: r.cupoQueda, moneda })} para el resto
              del mes.
            </span>
          </div>
          <div className="cn-dato">
            <strong>{formatearDinero({ centavos: r.apartado, moneda })}</strong>
            <span>apartados para tus obligaciones antes de gastar un peso.</span>
          </div>
        </aside>
      </div>
    </section>
  )
}

// Versión conectada al back: GET /api/finanzas/mapa.
export function ConstelacionConectada({
  onTramo,
  conTitulo = true,
}: {
  onTramo?: (tramo: Tramo) => void
  conTitulo?: boolean
}) {
  const [datos, setDatos] = useState<MapaPlata | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    let vigente = true
    fetch('/api/finanzas/mapa')
      .then((res) => {
        if (!res.ok) throw new Error(String(res.status))
        return res.json() as Promise<MapaPlata>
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
    return <p className="cn-vacio">No pudimos cargar el mapa. Intenta de nuevo en un momento.</p>
  if (!datos) return <p className="cn-vacio">Cargando tu mapa…</p>
  return <Constelacion datos={datos} onTramo={onTramo} conTitulo={conTitulo} />
}
