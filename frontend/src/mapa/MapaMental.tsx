// Mapa de la plata en estilo «mapa mental» (como el grafo de Obsidian).
// Centro: el mes. Izquierda: de dónde entró. Derecha: a qué alcancía fue y en qué se gastó.
import { useMemo, useState } from 'react'
import { formatearDinero } from '../lib/dinero'
import { CENTRO, calcularRadial, rutaEnlace } from './radial'
import type { NodoRadial } from './radial'
import type { MapaPlata, Tramo } from './tipos'
import './mapa-mental.css'

const ANCHO = 1000
const ALTO = 620

function nombre(id: string): string {
  if (id === CENTRO) return 'Tu mes'
  if (id.startsWith('agente:')) return 'Cupo del agente'
  return id.charAt(0).toUpperCase() + id.slice(1)
}

function clase(n: NodoRadial): string {
  if (n.tipo === 'centro') return 'mm-centro'
  if (n.tipo === 'ingreso') return 'mm-ingreso'
  if (n.actor === 'AGENTE_CON_APROBACION') return 'mm-aprobado'
  if (n.actor === 'AGENTE_AUTORIZACION_PREVIA') return 'mm-previo'
  if (n.actor === 'SIN_MOVER') return 'mm-quieto'
  return 'mm-alcancia'
}

interface Props {
  datos: MapaPlata
  onTramo?: (tramo: Tramo) => void
}

export function MapaMental({ datos, onTramo }: Props) {
  const r = useMemo(() => calcularRadial(datos.tramos, ANCHO, ALTO), [datos])
  const [foco, setFoco] = useState<string | null>(null)

  const conectado = (id: string) =>
    foco === null ||
    id === foco ||
    r.enlaces.some(
      (e) =>
        (e.desde.id === foco && e.hasta.id === id) || (e.hasta.id === foco && e.desde.id === id),
    )

  if (r.nodos.length === 0) {
    return (
      <section className="mm">
        <p className="mm-vacio">
          Todavía no entró plata este mes. Registra un ingreso para ver tu mapa.
        </p>
      </section>
    )
  }

  return (
    <section className="mm" aria-labelledby="mm-titulo">
      <header className="mm-cabecera">
        <h2 id="mm-titulo">Mapa de la plata</h2>
        <p>
          <strong>{formatearDinero(datos.total)}</strong> este mes · el tamaño es la plata, el color
          es quién la movió
        </p>
      </header>
      <svg viewBox={`0 0 ${ANCHO} ${ALTO}`} role="img" aria-label="Mapa mental de la plata del mes">
        <defs>
          <filter id="mm-brillo" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="6" result="b" />
            <feMerge>
              <feMergeNode in="b" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <pattern id="mm-puntos" width="22" height="22" patternUnits="userSpaceOnUse">
            <circle cx="1" cy="1" r="1" className="mm-punto" />
          </pattern>
        </defs>
        <rect width={ANCHO} height={ALTO} fill="url(#mm-puntos)" />

        {r.enlaces.map((e) => (
          <path
            key={`${e.desde.id}→${e.hasta.id}`}
            d={rutaEnlace(e)}
            className={`mm-enlace ${clase(e.hasta)}${conectado(e.hasta.id) && conectado(e.desde.id) ? '' : ' tenue'}`}
            strokeWidth={e.grosor}
            onClick={() => onTramo?.(e.tramo)}
          >
            <title>{`${nombre(e.desde.id)} → ${nombre(e.hasta.id)}: ${formatearDinero(e.tramo.monto)} (${e.tramo.porcentaje} %)`}</title>
          </path>
        ))}

        {r.nodos.map((n) => {
          const derecha = n.x >= ANCHO / 2
          const centro = n.tipo === 'centro'
          return (
            <g
              key={n.id}
              className={`mm-nodo ${clase(n)}${conectado(n.id) ? '' : ' tenue'}`}
              onMouseEnter={() => setFoco(n.id)}
              onMouseLeave={() => setFoco(null)}
            >
              <circle cx={n.x} cy={n.y} r={n.radio} filter="url(#mm-brillo)" />
              <text
                x={centro ? n.x : n.x + (derecha ? n.radio + 10 : -n.radio - 10)}
                y={centro ? n.y + n.radio + 22 : n.y - 4}
                textAnchor={centro ? 'middle' : derecha ? 'start' : 'end'}
                className="mm-nombre"
              >
                {nombre(n.id)}
              </text>
              <text
                x={centro ? n.x : n.x + (derecha ? n.radio + 10 : -n.radio - 10)}
                y={centro ? n.y + n.radio + 40 : n.y + 14}
                textAnchor={centro ? 'middle' : derecha ? 'start' : 'end'}
                className="mm-dato"
              >
                {formatearDinero({ centavos: n.centavos, moneda: datos.total.moneda })}
                {centro ? '' : ` · ${n.porcentaje} %`}
              </text>
            </g>
          )
        })}
      </svg>
      <ul className="mm-leyenda">
        <li>
          <span className="mm-muestra mm-ingreso" /> Ingresos
        </li>
        <li>
          <span className="mm-muestra mm-alcancia" /> Alcancías (reparto que aprobaste)
        </li>
        <li>
          <span className="mm-muestra mm-aprobado" /> Compra del agente con tu aprobación
        </li>
        <li>
          <span className="mm-muestra mm-previo" /> Compra con autorización previa
        </li>
        <li>
          <span className="mm-muestra mm-quieto" /> Libre
        </li>
      </ul>
    </section>
  )
}
