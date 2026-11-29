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

// Convierte texto ingresado por la persona ("39,05", "39.05", "100") a centavos enteros sin float.
export function parsearMontoACentavos(texto: string): number | null {
  const limpio = texto.trim().replace(/\s+/g, '')
  if (!limpio) return null

  const normalizado = limpio.includes(',') ? limpio.replace(/\./g, '').replace(',', '.') : limpio

  if (!/^\d+(\.\d{1,2})?$/.test(normalizado)) return null
  const [enteroStr, decStr = ''] = normalizado.split('.')
  const centavos = Number.parseInt(enteroStr, 10) * 100 + Number.parseInt(decStr.padEnd(2, '0'), 10)
  return Number.isSafeInteger(centavos) ? centavos : null
}
