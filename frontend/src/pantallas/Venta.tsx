import { useState } from 'react'
import type { ClienteApi } from '../api/cliente'
import type { Dinero } from '../api/tipos'
import { formatearDinero } from '../lib/dinero'
import './Venta.css'

interface PropsVenta {
  api: ClienteApi
  onNavegar: (destino: string) => void
  onNuevoPendiente: () => void
}

interface ProductoTienda {
  id: string
  nombre: string
  detalle: string
  precioNormal: Dinero
  precioBelo: Dinero
  costoProveedor: Dinero
}

interface VentaConfirmada {
  referencia: string
  medio: 'belopay' | 'otro'
  cobrado: Dinero
  costoProveedor: Dinero
  ganancia: Dinero
  producto: string
}

const PRODUCTOS_DEMO: ProductoTienda[] = [
  {
    id: 'audifonos-x',
    nombre: 'Audífonos inalámbricos X',
    detalle: 'Cancelación activa · Estuche USB-C · Despacho desde proveedor',
    precioNormal: { centavos: 5200, moneda: 'USD' },
    precioBelo: { centavos: 4940, moneda: 'USD' },
    costoProveedor: { centavos: 2940, moneda: 'USD' },
  },
  {
    id: 'soporte-aluminio',
    nombre: 'Soporte plegable de aluminio',
    detalle: 'Para laptop hasta 16" · Envío anticipado en 9 países',
    precioNormal: { centavos: 3400, moneda: 'USD' },
    precioBelo: { centavos: 3190, moneda: 'USD' },
    costoProveedor: { centavos: 1790, moneda: 'USD' },
  },
  {
    id: 'hub-usbc',
    nombre: 'Hub USB-C 7 en 1',
    detalle: 'HDMI 4K · Carga rápida 100 W · Sin inventario propio',
    precioNormal: { centavos: 4600, moneda: 'USD' },
    precioBelo: { centavos: 4320, moneda: 'USD' },
    costoProveedor: { centavos: 2520, moneda: 'USD' },
  },
]

function IconoCheck() {
  return (
    <svg
      width="15"
      height="15"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="venta-check"
      aria-hidden="true"
    >
      <path d="M5 13l4 4L19 7" />
    </svg>
  )
}

export function Venta({ api, onNavegar, onNuevoPendiente }: PropsVenta) {
  const [productoId, setProductoId] = useState<string>(PRODUCTOS_DEMO[0].id)
  const [venta, setVenta] = useState<VentaConfirmada | null>(null)
  const [secuencia, setSecuencia] = useState(904182)
  const [enviandoReparto, setEnviandoReparto] = useState(false)
  const [enviadoAReparto, setEnviadoAReparto] = useState(false)

  const producto = PRODUCTOS_DEMO.find((item) => item.id === productoId) ?? PRODUCTOS_DEMO[0]
  const ahorro: Dinero = {
    centavos: producto.precioNormal.centavos - producto.precioBelo.centavos,
    moneda: producto.precioBelo.moneda,
  }

  function simularPago(medio: 'belopay' | 'otro') {
    const cobrado = medio === 'belopay' ? producto.precioBelo : producto.precioNormal
    const ganancia: Dinero = {
      centavos: cobrado.centavos - producto.costoProveedor.centavos,
      moneda: cobrado.moneda,
    }
    const numero = secuencia
    setSecuencia((n) => n + 1)
    setVenta({
      referencia: `BELO-${numero}`,
      medio,
      cobrado,
      costoProveedor: producto.costoProveedor,
      ganancia,
      producto: producto.nombre,
    })
    setEnviadoAReparto(false)
  }

  async function enviarGananciaAlReparto() {
    if (!venta || enviadoAReparto) return
    setEnviandoReparto(true)
    try {
      await api.registrarIngreso({
        monto: venta.ganancia,
        concepto: `Venta ${venta.producto} (${venta.referencia})`,
      })
    } catch {
      // Sin backend local levantado: permite continuar la demostración hacia Bandeja/Finanzas.
    } finally {
      setEnviandoReparto(false)
      setEnviadoAReparto(true)
      onNuevoPendiente()
    }
  }

  const pasoActual = enviadoAReparto ? 4 : venta ? 3 : 1

  const pasosFlujo = [
    { numero: 1, texto: 'Comprador paga por adelantado' },
    { numero: 2, texto: 'Agente verifica el pago firmado' },
    { numero: 3, texto: 'Proveedor cobra costo y despacha' },
    { numero: 4, texto: 'Tu ganancia entra a tus alcancías' },
  ]

  return (
    <div className="venta">
      <header className="venta-encabezado">
        <div>
          <h1>Cobra con Belo en tu tienda</h1>
          <p>
            Tu página hecha con IA, en Tiendanube o en Shopify suma el botón Pagar con Belo: el
            comprador paga por adelantado y tú ves aquí cada cobro, con la ganancia repartida en tus
            alcancías.
          </p>
        </div>
      </header>

      <ol className="venta-pasos" aria-label="Cómo funciona una venta">
        {pasosFlujo.map((paso) => {
          const completado = paso.numero <= pasoActual && (paso.numero > 1 || Boolean(venta))
          const actual = paso.numero === pasoActual && !enviadoAReparto
          return (
            <li
              key={paso.numero}
              className={
                completado
                  ? 'venta-paso venta-paso-ok'
                  : actual
                    ? 'venta-paso venta-paso-actual'
                    : 'venta-paso'
              }
            >
              <span className="venta-paso-num">{paso.numero}</span>
              <span>{paso.texto}</span>
            </li>
          )
        })}
      </ol>

      <div className="venta-selector" role="group" aria-label="Elegir producto de ejemplo">
        {PRODUCTOS_DEMO.map((item) => (
          <button
            key={item.id}
            type="button"
            className={item.id === producto.id ? 'btn chip-producto-activo' : 'btn chip-ejemplo'}
            onClick={() => {
              setProductoId(item.id)
              setVenta(null)
              setEnviadoAReparto(false)
            }}
          >
            {item.nombre}
          </button>
        ))}
      </div>

      <div className="venta-layout">
        <section className="superficie pagina-venta" aria-label="Página de venta en tu tienda">
          <div className="navegador-barra" aria-hidden="true">
            <span className="navegador-puntos">
              <i />
              <i />
              <i />
            </span>
            <span className="navegador-url">🔒 tutienda.com</span>
          </div>
          <div className="pagina-venta-rol">
            <span className="badge badge-simulacion">Así se ve en tu tienda</span>
            <span className="badge badge-ejecutar">Pago anticipado</span>
          </div>

          <div className="pagina-venta-top">
            <div>
              <h2>{producto.nombre}</h2>
              <p className="campo-ayuda">{producto.detalle}</p>
            </div>
          </div>

          <div className="precios-comparados">
            <div className="precio-fila">
              <span>Otro medio de pago</span>
              <span className="monto precio-normal">{formatearDinero(producto.precioNormal)}</span>
            </div>

            <div className="precio-fila precio-belo-fila">
              <div>
                <strong>Paga con Belo (belopay)</strong>
                <span className="precio-ahorro">Ahorras {formatearDinero(ahorro)}</span>
              </div>
              <span className="monto precio-belo">{formatearDinero(producto.precioBelo)}</span>
            </div>
          </div>

          <div className="venta-botones">
            <button
              type="button"
              className="btn btn-primario"
              onClick={() => simularPago('belopay')}
            >
              Pagar con Belo
            </button>
            <button type="button" className="btn btn-sutil" onClick={() => simularPago('otro')}>
              Otro medio
            </button>
          </div>

          <div className="invitacion-belo">
            <h3>¿No tienes Belo?</h3>
            <p className="campo-ayuda">
              Puedes pagar desde tu banco sin instalar nada, o abrir tu cuenta en Belo y sumar:
            </p>
            <ul className="beneficios-lista">
              <li>
                <IconoCheck />
                <span>Cuenta en dólares digitales para cobrar y guardar</span>
              </li>
              <li>
                <IconoCheck />
                <span>Pagos con Pix y QR en Latinoamérica</span>
              </li>
              <li>
                <IconoCheck />
                <span>Rendimientos sobre tu saldo guardado</span>
              </li>
            </ul>
            <span className="venta-sello">Pago seguro · Belo simulado</span>
          </div>
        </section>

        <section
          className="superficie aviso-vendedor"
          aria-live="polite"
          aria-label="Aviso de venta al vendedor"
        >
          <div className="pagina-venta-rol">
            <span className="badge badge-acento">Lo que hace tu agente para ti</span>
          </div>

          {!venta ? (
            <div className="aviso-espera">
              <h2>Esperando pago confirmado</h2>
              <p>
                Prueba tocar <strong>Pagar con Belo</strong>: el agente verificará la firma del
                pago, pagará el costo al proveedor para despachar el pedido y separará tu ganancia
                neta.
              </p>
              <ul className="beneficios-lista">
                <li>
                  <IconoCheck />
                  <span>Sin pago confirmado por webhook firmado no hay despacho</span>
                </li>
                <li>
                  <IconoCheck />
                  <span>Cada referencia se procesa una sola vez (idempotencia)</span>
                </li>
                <li>
                  <IconoCheck />
                  <span>La ganancia entra directo al reparto de tus alcancías</span>
                </li>
              </ul>
            </div>
          ) : (
            <div className="aviso-confirmado">
              <div className="aviso-top">
                <div>
                  <h2>Venta confirmada</h2>
                  <p className="campo-ayuda">
                    {venta.producto} · <code>{venta.referencia}</code>
                  </p>
                </div>
                <span className="badge badge-ejecutar">Confirmado</span>
              </div>

              <div className="desglose-venta">
                <div className="desglose-fila">
                  <span>
                    Cobro recibido ({venta.medio === 'belopay' ? 'belopay' : 'otro medio'})
                  </span>
                  <span className="monto">{formatearDinero(venta.cobrado)}</span>
                </div>
                <div className="desglose-fila">
                  <span>Costo al proveedor (orden de despacho enviada)</span>
                  <span className="monto">− {formatearDinero(venta.costoProveedor)}</span>
                </div>
                <div className="desglose-fila desglose-ganancia">
                  <strong>Ganancia neta para tus alcancías</strong>
                  <strong className="monto">{formatearDinero(venta.ganancia)}</strong>
                </div>
              </div>

              <ul className="beneficios-lista">
                <li>
                  <IconoCheck />
                  <span>Aviso de pago firmado (HMAC-SHA256), simulado en esta demo</span>
                </li>
                <li>
                  <IconoCheck />
                  <span>Pedido validado y despachado en camino al comprador</span>
                </li>
              </ul>

              {enviadoAReparto ? (
                <div className="estado-bloque estado-bloque-ok" role="status">
                  <p>
                    Ganancia de {formatearDinero(venta.ganancia)} enviada como ingreso. Aprueba el
                    reparto con tu código en Bandeja.
                  </p>
                  <div className="aviso-acciones">
                    <button
                      type="button"
                      className="btn btn-primario"
                      onClick={() => onNavegar('/bandeja')}
                    >
                      Ir a Bandeja
                    </button>
                    <button
                      type="button"
                      className="btn btn-sutil"
                      onClick={() => {
                        setVenta(null)
                        setEnviadoAReparto(false)
                      }}
                    >
                      Simular otra venta
                    </button>
                  </div>
                </div>
              ) : (
                <div className="aviso-acciones">
                  <button
                    type="button"
                    className="btn btn-primario"
                    disabled={enviandoReparto}
                    onClick={enviarGananciaAlReparto}
                  >
                    {enviandoReparto ? 'Enviando...' : 'Enviar ganancia al reparto'}
                  </button>
                  <button type="button" className="btn btn-sutil" onClick={() => setVenta(null)}>
                    Reiniciar
                  </button>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
