import { useEffect, useMemo, useState } from 'react'
import { crearClienteApi } from './api/cliente'
import { finanzasEjemplo, operacionesEjemplo } from './api/mocks'
import type { Finanzas } from './api/tipos'
import { Icono, MarcaBelo, type NombreIcono } from './componentes/Iconos'
import { Portada } from './componentes/Portada'
import { debeMostrarPortada } from './lib/portada'
import { formatearDinero } from './lib/dinero'
import { Agente } from './pantallas/Agente'
import { Bandeja } from './pantallas/Bandeja'
import { Compra } from './pantallas/Compra'
import { Finanzas as PantallaFinanzas } from './pantallas/Finanzas'
import { Historial } from './pantallas/Historial'
import { Inicio } from './pantallas/Inicio'
import { Venta } from './pantallas/Venta'
import './App.css'

interface DefinicionRuta {
  ruta: string
  titulo: string
  etiquetaDock: string
  icono: NombreIcono
  descripcion: string
  rama: string
  puntos: string[]
}

const RUTAS: DefinicionRuta[] = [
  {
    ruta: '/',
    titulo: 'Inicio',
    etiquetaDock: 'Inicio',
    icono: 'inicio',
    descripcion: 'Resumen de tu saldo, alcancías, cupo del agente y actividad reciente.',
    rama: 'feat/ui-inicio',
    puntos: [
      'Mapa de la plata del mes con la Constelación de Belo.',
      'Saldo en alcancías y cupo disponible del agente.',
      'Últimos movimientos y operaciones pendientes de código.',
    ],
  },
  {
    ruta: '/agente',
    titulo: 'Agente',
    etiquetaDock: 'Agente',
    icono: 'agente',
    descripcion: 'Crea el agente, asigna su cupo y define las reglas de compra.',
    rama: 'feat/ui-agente',
    puntos: [
      'Alta del agente con cupo inicial desde el saldo principal.',
      'Recarga de cupo y edición de topes, categorías y marcas vetadas.',
      'Configuración de autorización previa con tope estricto.',
    ],
  },
  {
    ruta: '/compra',
    titulo: 'Pedir compra',
    etiquetaDock: 'Compra',
    icono: 'compra',
    descripcion:
      'Evalúa opciones del catálogo con porcentaje de coincidencia, razones y veredicto.',
    rama: 'feat/ui-compra',
    puntos: [
      'Formulario de pedido con presupuesto máximo y atributos clave.',
      'Lista de candidatos evaluados con puntaje y criterios cumplidos.',
      'Veredicto claro: ejecutar, pedir aprobación o rechazar.',
    ],
  },
  {
    ruta: '/bandeja',
    titulo: 'Bandeja de aprobación',
    etiquetaDock: 'Bandeja',
    icono: 'bandeja',
    descripcion: 'Revisa compras y repartos pendientes y autoriza con tu código de un solo uso.',
    rama: 'feat/ui-bandeja',
    puntos: [
      'Operaciones pendientes con cuenta regresiva de 15 minutos.',
      'Correo simulado visible con el código de verificación en modo demo.',
      'Acciones de aprobar y rechazar con manejo de errores del contrato.',
    ],
  },
  {
    ruta: '/finanzas',
    titulo: 'Finanzas',
    etiquetaDock: 'Finanzas',
    icono: 'finanzas',
    descripcion: 'Organiza tus alcancías, el plan de reparto por prioridad y cada nuevo ingreso.',
    rama: 'feat/ui-finanzas',
    puntos: [
      'Situación del mes: ingresos, obligaciones reservadas y saldo libre.',
      'Plan de reparto ordenado por prioridad (monto fijo o porcentaje).',
      'Registro de ingreso con propuesta lista para aprobar.',
    ],
  },
  {
    ruta: '/historial',
    titulo: 'Historial',
    etiquetaDock: 'Historial',
    icono: 'historial',
    descripcion: 'Registro inmutable de compras y repartos con la explicación de cada decisión.',
    rama: 'feat/ui-historial',
    puntos: [
      'Listado cronológico de movimientos ejecutados.',
      'Detalle de monto, fecha, cupo resultante y explicación legible.',
      'Filtros para revisar compras del agente o repartos de ingresos.',
    ],
  },
  {
    ruta: '/venta',
    titulo: 'Cobra con Belo en tu tienda',
    etiquetaDock: 'Venta',
    icono: 'venta',
    descripcion: 'Pagar con Belo en tu propia tienda; la ganancia llega a tus alcancías.',
    rama: 'feat/ui-venta',
    puntos: [
      'Página de venta con descuento por pagar con Belo e invitación a belopay.',
      'Validación de webhook firmado y orden de despacho al proveedor.',
      'Envío automático de la ganancia neta al reparto de ingresos.',
    ],
  },
]

function normalizarRuta(pathname: string): string {
  if (pathname.length > 1 && pathname.endsWith('/')) {
    return pathname.slice(0, -1)
  }
  return pathname || '/'
}

// En la versión desplegada nunca se muestran datos de ejemplo: si el backend no
// responde, se dice. Los ejemplos solo sirven en desarrollo, sin backend levantado.
const EXIGE_BACKEND = import.meta.env.PROD

type Conexion = 'probando' | 'lista' | 'caida'

export default function App() {
  const [rutaActual, setRutaActual] = useState<string>(() =>
    normalizarRuta(window.location.pathname),
  )
  const [finanzas, setFinanzas] = useState<Finanzas>(finanzasEjemplo)
  const [pendientes, setPendientes] = useState<number>(operacionesEjemplo.length)
  const [conexion, setConexion] = useState<Conexion>(EXIGE_BACKEND ? 'probando' : 'lista')
  const [intento, setIntento] = useState(0)
  const [portada, setPortada] = useState<boolean>(debeMostrarPortada)

  const apiReal = useMemo(() => crearClienteApi({ modo: 'real' }), [])

  useEffect(() => {
    const manejarPopState = () => setRutaActual(normalizarRuta(window.location.pathname))
    window.addEventListener('popstate', manejarPopState)
    return () => window.removeEventListener('popstate', manejarPopState)
  }, [])

  useEffect(() => {
    let activo = true

    Promise.all([apiReal.obtenerFinanzas(), apiReal.listarOperaciones('PENDIENTE')])
      .then(([finanzasResp, ops]) => {
        if (!activo) return
        if (finanzasResp.alcancias.length > 0 || finanzasResp.ingresos_del_mes.centavos > 0) {
          setFinanzas(finanzasResp)
        }
        setPendientes(ops.length)
        setConexion('lista')
      })
      .catch(() => {
        if (!activo) return
        // En desarrollo, sin backend levantado, se mantienen los datos de MAPA_DEMO_COMPLETO.
        if (EXIGE_BACKEND) setConexion('caida')
      })

    return () => {
      activo = false
    }
  }, [apiReal, intento])

  function reintentarConexion() {
    setConexion('probando')
    setIntento((n) => n + 1)
  }

  function irA(destino: string) {
    if (destino === rutaActual) return
    window.history.pushState({}, '', destino)
    setRutaActual(destino)
  }

  function navegar(destino: string, evento: React.MouseEvent<HTMLAnchorElement>) {
    if (evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) {
      return
    }
    evento.preventDefault()
    irA(destino)
  }

  const vistaActiva = RUTAS.find((item) => item.ruta === rutaActual) ?? null

  return (
    <div className="app-shell">
      {portada ? <Portada onEntrar={() => setPortada(false)} /> : null}
      <header className="barra-superior">
        <div className="barra-superior-interior">
          <a href="/" className="marca" onClick={(e) => navegar('/', e)}>
            <MarcaBelo />
            <span className="marca-nombre">Evolutronia</span>
          </a>

          <span className="badge badge-simulacion">Belo simulado</span>
        </div>
      </header>

      <main className="contenido">
        {conexion === 'probando' ? (
          <section className="estado-bloque" aria-live="polite">
            <h1>Conectando con Belo simulado…</h1>
          </section>
        ) : conexion === 'caida' ? (
          <section className="estado-bloque" role="alert">
            <h1>No pudimos conectar con Belo simulado</h1>
            <p>No mostramos datos de ejemplo para no confundirte. Reintenta en unos segundos.</p>
            <div>
              <button type="button" className="btn btn-primario" onClick={reintentarConexion}>
                Reintentar
              </button>
            </div>
          </section>
        ) : rutaActual === '/' ? (
          <Inicio api={apiReal} onNavegar={irA} />
        ) : rutaActual === '/agente' ? (
          <Agente api={apiReal} />
        ) : rutaActual === '/bandeja' ? (
          <Bandeja api={apiReal} onNavegar={irA} onCambioPendientes={setPendientes} />
        ) : rutaActual === '/compra' ? (
          <Compra api={apiReal} onNavegar={irA} />
        ) : rutaActual === '/finanzas' ? (
          <PantallaFinanzas
            api={apiReal}
            onNavegar={irA}
            onNuevoPendiente={() => setPendientes((n) => n + 1)}
          />
        ) : rutaActual === '/historial' ? (
          <Historial api={apiReal} onNavegar={irA} />
        ) : rutaActual === '/venta' ? (
          <Venta
            api={apiReal}
            onNavegar={irA}
            onNuevoPendiente={() => setPendientes((n) => n + 1)}
          />
        ) : vistaActiva ? (
          <>
            <header className="encabezado-vista">
              <div>
                <h1>{vistaActiva.titulo}</h1>
                <p>{vistaActiva.descripcion}</p>
              </div>
              <span className="badge badge-ejecutar">Base lista</span>
            </header>

            <section className="resumen-linea" aria-label="Estado general de la cuenta">
              <div className="superficie dato-clave">
                <span className="dato-etiqueta">Ingresos del mes</span>
                <span className="monto dato-valor">
                  {formatearDinero(finanzas.ingresos_del_mes)}
                </span>
              </div>
              <div className="superficie dato-clave">
                <span className="dato-etiqueta">Saldo libre</span>
                <span className="monto dato-valor">{formatearDinero(finanzas.libre)}</span>
              </div>
              <div className="superficie dato-clave">
                <span className="dato-etiqueta">Aprobaciones pendientes</span>
                <span className="monto dato-valor">{pendientes}</span>
              </div>
            </section>

            <section className="superficie panel-ruta">
              <h2>Qué entra en esta pantalla</h2>
              <ul className="panel-ruta-lista">
                {vistaActiva.puntos.map((punto) => (
                  <li key={punto}>{punto}</li>
                ))}
              </ul>
              <p className="dato-etiqueta">
                Implementación funcional planificada en la rama <code>{vistaActiva.rama}</code>.
              </p>
            </section>
          </>
        ) : (
          <section className="estado-bloque">
            <h1>Página no encontrada</h1>
            <p>La dirección {rutaActual} no existe en Evolutronia.</p>
            <div>
              <a href="/" className="btn btn-primario" onClick={(e) => navegar('/', e)}>
                Volver a Inicio
              </a>
            </div>
          </section>
        )}
      </main>

      <div className="dock-envoltorio">
        <nav className="dock-flotante" aria-label="Navegación principal">
          {RUTAS.map((item) => {
            const activa = item.ruta === rutaActual
            return (
              <a
                key={item.ruta}
                href={item.ruta}
                onClick={(e) => navegar(item.ruta, e)}
                className={activa ? 'dock-item dock-item-activo' : 'dock-item'}
                aria-label={item.titulo}
                aria-current={activa ? 'page' : undefined}
                data-etiqueta={item.etiquetaDock}
              >
                <Icono nombre={item.icono} />
                {item.ruta === '/bandeja' && pendientes > 0 ? (
                  <span className="dock-contador" aria-hidden="true">
                    {pendientes}
                  </span>
                ) : null}
              </a>
            )
          })}
        </nav>
      </div>
    </div>
  )
}
