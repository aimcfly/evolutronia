import { useEffect, useState } from 'react'
import type { ClienteApi } from '../api/cliente'
import { agentesEjemplo, cuentaEjemplo } from '../api/mocks'
import type { Agente as AgenteTipo, Cuenta, ReglasEntrada } from '../api/tipos'
import { formatearDinero, parsearMontoACentavos } from '../lib/dinero'
import './Agente.css'

interface PropsAgente {
  api: ClienteApi
}

interface FormularioReglas {
  topeCompra: string
  umbral: number
  categorias: string
  marcasVetadas: string
  comercios: string
  autorizacionPrevia: boolean
  topeAutorizacionPrevia: string
}

function centavosAInput(centavos: number): string {
  const entero = Math.trunc(centavos / 100)
  const resto = centavos % 100
  return resto === 0 ? String(entero) : `${entero},${String(resto).padStart(2, '0')}`
}

function listaATexto(items?: string[]): string {
  return items && items.length > 0 ? items.join(', ') : ''
}

function textoALista(texto: string): string[] {
  return texto
    .split(',')
    .map((item) => item.trim())
    .filter((item) => item.length > 0)
}

function formularioDesdeAgente(agente: AgenteTipo): FormularioReglas {
  return {
    topeCompra: centavosAInput(agente.reglas.tope_por_compra.centavos),
    umbral: agente.reglas.umbral_coincidencia,
    categorias: listaATexto(agente.reglas.categorias_permitidas),
    marcasVetadas: listaATexto(agente.reglas.marcas_vetadas),
    comercios: listaATexto(agente.reglas.comercios_vinculados),
    autorizacionPrevia: agente.reglas.automatico,
    topeAutorizacionPrevia: agente.reglas.tope_automatico
      ? centavosAInput(agente.reglas.tope_automatico.centavos)
      : '',
  }
}

export function Agente({ api }: PropsAgente) {
  const [agente, setAgente] = useState<AgenteTipo | null>(agentesEjemplo[0])
  const [cuenta, setCuenta] = useState<Cuenta>(cuentaEjemplo)
  const [usaBackendReal, setUsaBackendReal] = useState(false)

  const [nombreNuevo, setNombreNuevo] = useState('Agente de compras')
  const [cupoInicial, setCupoInicial] = useState('100')
  const [montoRecarga, setMontoRecarga] = useState('50')
  const [form, setForm] = useState<FormularioReglas>(() => formularioDesdeAgente(agentesEjemplo[0]))

  const [guardando, setGuardando] = useState(false)
  const [aviso, setAviso] = useState<{ tipo: 'ok' | 'error'; texto: string } | null>(null)

  useEffect(() => {
    let activo = true

    Promise.all([api.listarAgentes(), api.obtenerCuenta()])
      .then(([lista, cuentaResp]) => {
        if (!activo) return
        setUsaBackendReal(true)
        setCuenta(cuentaResp)
        const primero = lista[0] ?? null
        setAgente(primero)
        if (primero) {
          setForm(formularioDesdeAgente(primero))
        }
      })
      .catch(() => {
        // Sin backend local levantado: trabaja sobre el agente de ejemplo coherente con el mapa.
      })

    return () => {
      activo = false
    }
  }, [api])

  function construirReglas(): { reglas: ReglasEntrada } | { error: string } {
    const moneda = agente?.cupo_disponible.moneda ?? cuenta.saldo_principal.moneda
    const topeCentavos = parsearMontoACentavos(form.topeCompra)
    if (topeCentavos === null || topeCentavos <= 0) {
      return { error: 'Ingresa un tope por compra válido mayor a cero.' }
    }

    let topeAutomatico = null
    if (form.autorizacionPrevia) {
      const autoCentavos = parsearMontoACentavos(form.topeAutorizacionPrevia)
      if (autoCentavos === null || autoCentavos <= 0) {
        return { error: 'Ingresa un tope válido para la autorización previa.' }
      }
      if (autoCentavos > topeCentavos) {
        return { error: 'El tope de autorización previa no puede superar el tope por compra.' }
      }
      topeAutomatico = { centavos: autoCentavos, moneda }
    }

    return {
      reglas: {
        tope_por_compra: { centavos: topeCentavos, moneda },
        categorias_permitidas: textoALista(form.categorias),
        marcas_vetadas: textoALista(form.marcasVetadas),
        comercios_vinculados: textoALista(form.comercios),
        umbral_coincidencia: form.umbral,
        automatico: form.autorizacionPrevia,
        tope_automatico: topeAutomatico,
      },
    }
  }

  async function manejarCrearAgente(evento: React.FormEvent) {
    evento.preventDefault()
    setAviso(null)

    const cupoCentavos = parsearMontoACentavos(cupoInicial)
    if (!nombreNuevo.trim()) {
      setAviso({ tipo: 'error', texto: 'Escribe un nombre para el agente.' })
      return
    }
    if (cupoCentavos === null || cupoCentavos <= 0) {
      setAviso({ tipo: 'error', texto: 'Ingresa un cupo inicial válido mayor a cero.' })
      return
    }

    const resultado = construirReglas()
    if ('error' in resultado) {
      setAviso({ tipo: 'error', texto: resultado.error })
      return
    }

    const moneda = cuenta.saldo_principal.moneda
    setGuardando(true)
    try {
      if (usaBackendReal) {
        const creado = await api.crearAgente({
          nombre: nombreNuevo.trim(),
          cupo: { centavos: cupoCentavos, moneda },
          reglas: resultado.reglas,
        })
        const cuentaActual = await api.obtenerCuenta()
        setAgente(creado)
        setCuenta(cuentaActual)
        setForm(formularioDesdeAgente(creado))
      } else {
        if (cupoCentavos > cuenta.saldo_principal.centavos) {
          throw new Error('Tu saldo principal no alcanza para ese cupo inicial.')
        }
        const creado: AgenteTipo = {
          id: 'ag-1',
          nombre: nombreNuevo.trim(),
          cupo_disponible: { centavos: cupoCentavos, moneda },
          reglas: { ...resultado.reglas, congelado: false },
        }
        setAgente(creado)
        setCuenta({
          saldo_principal: {
            centavos: cuenta.saldo_principal.centavos - cupoCentavos,
            moneda,
          },
        })
      }
      setAviso({ tipo: 'ok', texto: 'Agente creado y listo para operar bajo tus reglas.' })
    } catch (err) {
      setAviso({
        tipo: 'error',
        texto: err instanceof Error ? err.message : 'No se pudo crear el agente.',
      })
    } finally {
      setGuardando(false)
    }
  }

  async function manejarRecarga(evento: React.FormEvent) {
    evento.preventDefault()
    if (!agente) return
    setAviso(null)

    const centavos = parsearMontoACentavos(montoRecarga)
    if (centavos === null || centavos <= 0) {
      setAviso({ tipo: 'error', texto: 'Ingresa un monto válido mayor a cero para recargar.' })
      return
    }

    const moneda = agente.cupo_disponible.moneda
    setGuardando(true)
    try {
      if (usaBackendReal) {
        const actualizado = await api.asignarCupo(agente.id, { centavos, moneda })
        const cuentaActual = await api.obtenerCuenta()
        setAgente(actualizado)
        setCuenta(cuentaActual)
      } else {
        if (centavos > cuenta.saldo_principal.centavos) {
          throw new Error('El saldo principal no alcanza para transferir ese monto.')
        }
        setAgente({
          ...agente,
          cupo_disponible: {
            centavos: agente.cupo_disponible.centavos + centavos,
            moneda,
          },
        })
        setCuenta({
          saldo_principal: {
            centavos: cuenta.saldo_principal.centavos - centavos,
            moneda,
          },
        })
      }
      setAviso({
        tipo: 'ok',
        texto: `Se sumaron ${formatearDinero({ centavos, moneda })} al cupo del agente.`,
      })
    } catch (err) {
      setAviso({
        tipo: 'error',
        texto: err instanceof Error ? err.message : 'No se pudo actualizar el cupo.',
      })
    } finally {
      setGuardando(false)
    }
  }

  async function manejarGuardarReglas(evento: React.FormEvent) {
    evento.preventDefault()
    if (!agente) return
    setAviso(null)

    const resultado = construirReglas()
    if ('error' in resultado) {
      setAviso({ tipo: 'error', texto: resultado.error })
      return
    }

    setGuardando(true)
    try {
      if (usaBackendReal) {
        const actualizado = await api.actualizarReglas(agente.id, resultado.reglas)
        setAgente(actualizado)
        setForm(formularioDesdeAgente(actualizado))
      } else {
        setAgente({
          ...agente,
          reglas: { ...resultado.reglas, congelado: agente.reglas.congelado },
        })
      }
      setAviso({ tipo: 'ok', texto: 'Reglas actualizadas.' })
    } catch (err) {
      setAviso({
        tipo: 'error',
        texto: err instanceof Error ? err.message : 'No se pudieron guardar las reglas.',
      })
    } finally {
      setGuardando(false)
    }
  }

  async function manejarCongelar() {
    if (!agente) return
    setAviso(null)
    const estabaCongelado = Boolean(agente.reglas.congelado)

    setGuardando(true)
    try {
      if (usaBackendReal) {
        if (estabaCongelado) {
          await api.descongelarAgente(agente.id)
        } else {
          await api.congelarAgente(agente.id)
        }
      }
      setAgente({
        ...agente,
        reglas: { ...agente.reglas, congelado: !estabaCongelado },
      })
      setAviso({
        tipo: 'ok',
        texto: estabaCongelado
          ? 'Agente reactivado. Puede volver a evaluar compras bajo tus reglas.'
          : 'Agente congelado. Rechazará cualquier compra hasta que lo reactives.',
      })
    } catch (err) {
      setAviso({
        tipo: 'error',
        texto: err instanceof Error ? err.message : 'No se pudo cambiar el estado del agente.',
      })
    } finally {
      setGuardando(false)
    }
  }

  const congelado = Boolean(agente?.reglas.congelado)

  return (
    <div className="agente">
      <header className="agente-encabezado">
        <div>
          <div className="agente-titulo-fila">
            <h1>{agente ? agente.nombre : 'Crear agente'}</h1>
            {agente ? (
              <span className={congelado ? 'badge badge-rechazar' : 'badge badge-ejecutar'}>
                {congelado ? 'Congelado' : 'Activo'}
              </span>
            ) : null}
          </div>
          <p>
            Solo tú puedes modificar el cupo, las reglas de compra y el estado de bloqueo del
            agente.
          </p>
        </div>

        {agente ? (
          <button
            type="button"
            className={congelado ? 'btn btn-primario' : 'btn btn-peligro'}
            disabled={guardando}
            onClick={manejarCongelar}
          >
            {congelado ? 'Reactivar agente' : 'Congelar agente'}
          </button>
        ) : null}
      </header>

      {congelado ? (
        <div className="estado-bloque estado-bloque-error" role="status">
          <h3>Agente congelado</h3>
          <p>
            Todas las compras quedan bloqueadas automáticamente hasta que vuelvas a reactivarlo.
          </p>
        </div>
      ) : null}

      {aviso ? (
        <div
          className={
            aviso.tipo === 'error'
              ? 'estado-bloque estado-bloque-error'
              : 'estado-bloque estado-bloque-ok'
          }
          role={aviso.tipo === 'error' ? 'alert' : 'status'}
        >
          <p>{aviso.texto}</p>
        </div>
      ) : null}

      {agente ? (
        <section className="agente-cupo-grid" aria-label="Cupo y recarga">
          <div className="superficie cupo-resumen">
            <div>
              <span className="campo-etiqueta">Cupo disponible del agente</span>
              <span className="monto cupo-valor">{formatearDinero(agente.cupo_disponible)}</span>
            </div>
            <div className="cupo-secundario">
              <span className="campo-etiqueta">Saldo principal en Belo</span>
              <span className="monto">{formatearDinero(cuenta.saldo_principal)}</span>
            </div>
          </div>

          <form className="superficie cupo-form" onSubmit={manejarRecarga}>
            <h2>Recargar cupo</h2>
            <p className="campo-ayuda">
              Transfiere fondos desde tu saldo principal a la alcancía dedicada del agente.
            </p>
            <div className="recarga-atajos">
              {['25', '50', '100'].map((valor) => (
                <button
                  key={valor}
                  type="button"
                  className="btn btn-sutil btn-compacto"
                  onClick={() => setMontoRecarga(valor)}
                >
                  + US$ {valor}
                </button>
              ))}
            </div>
            <div className="recarga-fila">
              <label className="campo-crece">
                <span className="campo-etiqueta">Monto (USD)</span>
                <input
                  type="text"
                  inputMode="decimal"
                  value={montoRecarga}
                  onChange={(e) => setMontoRecarga(e.target.value)}
                  placeholder="50,00"
                />
              </label>
              <button type="submit" className="btn btn-primario" disabled={guardando}>
                Cargar cupo
              </button>
            </div>
          </form>
        </section>
      ) : null}

      <form
        className="superficie reglas-form"
        onSubmit={agente ? manejarGuardarReglas : manejarCrearAgente}
      >
        <div className="reglas-cabecera">
          <h2>{agente ? 'Reglas de compra' : 'Configuración inicial'}</h2>
          <p className="campo-ayuda">
            Los límites se validan en código antes de evaluar o ejecutar cualquier pago.
          </p>
        </div>

        {!agente ? (
          <div className="reglas-grid">
            <label className="campo">
              <span className="campo-etiqueta">Nombre del agente</span>
              <input
                type="text"
                value={nombreNuevo}
                onChange={(e) => setNombreNuevo(e.target.value)}
                required
              />
            </label>
            <label className="campo">
              <span className="campo-etiqueta">Cupo inicial (USD)</span>
              <input
                type="text"
                inputMode="decimal"
                value={cupoInicial}
                onChange={(e) => setCupoInicial(e.target.value)}
                required
              />
            </label>
          </div>
        ) : null}

        <div className="reglas-grid">
          <label className="campo">
            <span className="campo-etiqueta">Tope por compra (USD)</span>
            <input
              type="text"
              inputMode="decimal"
              value={form.topeCompra}
              onChange={(e) => setForm({ ...form, topeCompra: e.target.value })}
              placeholder="60,00"
              required
            />
          </label>

          <label className="campo">
            <span className="campo-etiqueta">Umbral mínimo de coincidencia ({form.umbral} %)</span>
            <input
              type="range"
              min={0}
              max={100}
              step={5}
              value={form.umbral}
              onChange={(e) => setForm({ ...form, umbral: Number(e.target.value) })}
            />
          </label>

          <label className="campo">
            <span className="campo-etiqueta">Categorías permitidas</span>
            <input
              type="text"
              value={form.categorias}
              onChange={(e) => setForm({ ...form, categorias: e.target.value })}
              placeholder="electronica, accesorios (vacío = cualquiera)"
            />
          </label>

          <label className="campo">
            <span className="campo-etiqueta">Marcas vetadas</span>
            <input
              type="text"
              value={form.marcasVetadas}
              onChange={(e) => setForm({ ...form, marcasVetadas: e.target.value })}
              placeholder="GenericaX"
            />
          </label>

          <label className="campo campo-ancho">
            <span className="campo-etiqueta">Comercios vinculados</span>
            <input
              type="text"
              value={form.comercios}
              onChange={(e) => setForm({ ...form, comercios: e.target.value })}
              placeholder="Tienda simulada (vacío = cualquiera)"
            />
          </label>
        </div>

        <div className="reglas-autorizacion">
          <label className="interruptor-fila">
            <input
              type="checkbox"
              checked={form.autorizacionPrevia}
              onChange={(e) =>
                setForm({
                  ...form,
                  autorizacionPrevia: e.target.checked,
                  topeAutorizacionPrevia:
                    e.target.checked && !form.topeAutorizacionPrevia
                      ? '25'
                      : form.topeAutorizacionPrevia,
                })
              }
            />
            <span>
              <strong>Habilitar autorización previa</strong>
              <span className="campo-ayuda">
                Si está desactivada, toda compra requiere tu código de aprobación en Bandeja.
              </span>
            </span>
          </label>

          {form.autorizacionPrevia ? (
            <label className="campo tope-previa">
              <span className="campo-etiqueta">Tope de autorización previa (USD)</span>
              <input
                type="text"
                inputMode="decimal"
                value={form.topeAutorizacionPrevia}
                onChange={(e) => setForm({ ...form, topeAutorizacionPrevia: e.target.value })}
                placeholder="25,00"
                required
              />
            </label>
          ) : null}
        </div>

        <div className="reglas-acciones">
          <button type="submit" className="btn btn-primario" disabled={guardando}>
            {guardando ? 'Guardando...' : agente ? 'Guardar reglas' : 'Crear agente'}
          </button>
        </div>
      </form>
    </div>
  )
}
