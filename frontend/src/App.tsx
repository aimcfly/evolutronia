import { useEffect, useMemo, useState } from 'react'
import { crearClienteApi } from './api/cliente'
import type { Cuenta, ModoApi } from './api/tipos'
import { Icono, MarcaBelo, type NombreIcono } from './componentes/Iconos'
import { formatearDinero } from './lib/dinero'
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
    descripcion: 'Resumen de tu saldo principal, alcancías, cupo del agente y última actividad.',
    rama: 'feat/ui-historial',
    puntos: [
      'Saldo principal en Belo y mapa visual de cómo se movió tu plata.',
      'Cupo disponible del agente y operaciones esperando tu código.',
      'Acceso rápido a los últimos movimientos con su explicación.',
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
]

function normalizarRuta(pathname: string): string {
  if (pathname.length > 1 && pathname.endsWith('/')) {
    return pathname.slice(0, -1)
  }
  return pathname || '/'
}

export default function App() {
  const [rutaActual, setRutaActual] = useState<string>(() =>
    normalizarRuta(window.location.pathname),
  )
  const [modoApi, setModoApi] = useState<ModoApi>('simulado')
  const [cuenta, setCuenta] = useState<Cuenta | null>(null)
  const [pendientes, setPendientes] = useState<number>(0)
  const [errorCarga, setErrorCarga] = useState<string | null>(null)

  const api = useMemo(() => crearClienteApi({ modo: modoApi }), [modoApi])

  useEffect(() => {
    const manejarPopState = () => setRutaActual(normalizarRuta(window.location.pathname))
    window.addEventListener('popstate', manejarPopState)
    return () => window.removeEventListener('popstate', manejarPopState)
  }, [])

  useEffect(() => {
    let activo = true

    Promise.all([api.obtenerCuenta(), api.listarOperaciones('PENDIENTE')])
      .then(([cuentaResp, ops]) => {
        if (!activo) return
        setErrorCarga(null)
        setCuenta(cuentaResp)
        setPendientes(ops.length)
      })
      .catch((error: unknown) => {
        if (!activo) return
        setCuenta(null)
        setPendientes(0)
        setErrorCarga(
          error instanceof Error
            ? error.message
            : 'No se pudo conectar con el servidor. Cambia a modo simulado para continuar.',
        )
      })

    return () => {
      activo = false
    }
  }, [api])

  function navegar(destino: string, evento: React.MouseEvent<HTMLAnchorElement>) {
    if (evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) {
      return
    }
    evento.preventDefault()
    if (destino === rutaActual) return
    window.history.pushState({}, '', destino)
    setRutaActual(destino)
  }

  const vistaActiva = RUTAS.find((item) => item.ruta === rutaActual) ?? null

  return (
    <div className="app-shell">
      <header className="barra-superior">
        <div className="barra-superior-interior">
          <a href="/" className="marca" onClick={(e) => navegar('/', e)}>
            <MarcaBelo />
            <span className="marca-nombre">Evolutronia</span>
          </a>

          <div className="barra-acciones">
            <span className="badge badge-simulacion">Belo simulado</span>
            <div className="selector-modo" role="group" aria-label="Origen de datos">
              <button
                type="button"
                aria-pressed={modoApi === 'simulado'}
                onClick={() => setModoApi('simulado')}
              >
                Simulado
              </button>
              <button
                type="button"
                aria-pressed={modoApi === 'real'}
                onClick={() => setModoApi('real')}
              >
                API local
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="contenido">
        {vistaActiva ? (
          <>
            <header className="encabezado-vista">
              <div>
                <h1>{vistaActiva.titulo}</h1>
                <p>{vistaActiva.descripcion}</p>
              </div>
              <span className="badge badge-ejecutar">Base lista</span>
            </header>

            {errorCarga ? (
              <div className="estado-bloque estado-bloque-error" role="alert">
                <h3>Sin conexión con /api</h3>
                <p>{errorCarga}</p>
                <div>
                  <button
                    type="button"
                    className="btn btn-primario"
                    onClick={() => setModoApi('simulado')}
                  >
                    Usar datos simulados
                  </button>
                </div>
              </div>
            ) : (
              <section className="resumen-linea" aria-label="Estado general de la cuenta">
                <div className="superficie dato-clave">
                  <span className="dato-etiqueta">Saldo principal</span>
                  <span className="monto dato-valor">
                    {cuenta ? formatearDinero(cuenta.saldo_principal) : 'Cargando...'}
                  </span>
                </div>
                <div className="superficie dato-clave">
                  <span className="dato-etiqueta">Aprobaciones pendientes</span>
                  <span className="monto dato-valor">{pendientes}</span>
                </div>
                <div className="superficie dato-clave">
                  <span className="dato-etiqueta">Origen de datos</span>
                  <span className="dato-valor">
                    {modoApi === 'simulado' ? 'Contrato simulado' : 'Servidor local'}
                  </span>
                </div>
              </section>
            )}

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
