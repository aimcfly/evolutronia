import { useEffect } from 'react'
import { MarcaBelo } from './Iconos'
import { CLAVE_PORTADA_VISTA } from '../lib/portada'
// Logo de Belo tomado de belo.app (sponsor del reto); se muestra como «con Belo».
import logoBelo from '../assets/belo-logo.svg'
import capturaApp from '../assets/portada-app.webp'
import './Portada.css'

const REPO = 'https://github.com/aimcfly/evolutronia'

const HACE: { verbo: string; detalle: string }[] = [
  { verbo: 'Compra', detalle: 'con tu cupo' },
  { verbo: 'Cobra', detalle: 'en tu tienda' },
  { verbo: 'Reparte', detalle: 'en alcancías' },
]

export function Portada({ onEntrar }: { onEntrar: () => void }) {
  useEffect(() => {
    // Mientras se ve la portada, la app de atrás no se desplaza.
    const antes = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = antes
    }
  }, [])

  function entrar() {
    try {
      window.localStorage.setItem(CLAVE_PORTADA_VISTA, '1')
    } catch {
      // Sin almacenamiento (modo privado): la portada vuelve a salir la próxima vez.
    }
    onEntrar()
  }

  return (
    <div className="portada" role="dialog" aria-modal="true" aria-labelledby="portada-titulo">
      <div className="portada-contenido">
        <header className="portada-cabecera">
          <span className="portada-marca">
            <MarcaBelo />
            <span>Evolutronia</span>
          </span>
          <span className="portada-con">
            con
            <img src={logoBelo} alt="Belo" width={56} height={31} />
          </span>
        </header>

        <div className="portada-cuerpo">
          <div className="portada-principal">
            <h1 id="portada-titulo" className="portada-titulo">
              <span className="portada-linea">Tu agente de compras y ventas.</span>
              <span className="portada-linea portada-acento">Con tus reglas.</span>
            </h1>
            <ul className="portada-hace" aria-label="Qué hace el agente">
              {HACE.map((h) => (
                <li key={h.verbo}>
                  <strong>{h.verbo}</strong>
                  <span>{h.detalle}</span>
                </li>
              ))}
            </ul>
          </div>

          <figure className="portada-telefono">
            <img
              src={capturaApp}
              alt="La app: lo que hizo tu agente y tus alcancías"
              width={520}
              height={1040}
            />
          </figure>

          <div className="portada-acciones">
            <button type="button" className="portada-entrar" onClick={entrar}>
              Entrar a la demo
              <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
                <path
                  d="M5 12h13m-5-6 6 6-6 6"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </button>
            <p className="portada-nota">
              Belo simulado · sin cuenta ·{' '}
              <a href={REPO} target="_blank" rel="noreferrer">
                código en GitHub
              </a>
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
