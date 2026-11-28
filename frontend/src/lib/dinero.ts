// El backend maneja la plata en centavos enteros (ver docs/contrato-api.yaml).
// Toda conversión a texto para mostrar pasa por aquí sin usar decimales binarios.

export interface Dinero {
  centavos: number
  moneda: string
}

function agruparMiles(valorEntero: number): string {
  return String(valorEntero).replace(/\B(?=(\d{3})+(?!\d))/g, '.')
}

export function formatearDinero({ centavos, moneda }: Dinero): string {
  if (!Number.isInteger(centavos)) {
    throw new RangeError('Dinero.centavos debe ser un número entero')
  }
  const absoluto = Math.abs(centavos)
  const unidades = Math.trunc(absoluto / 100)
  const resto = String(absoluto % 100).padStart(2, '0')
  const signo = centavos < 0 ? '-' : ''
  const prefijo = moneda === 'USD' ? 'US$' : moneda
  return `${signo}${prefijo} ${agruparMiles(unidades)},${resto}`
}
