// El backend maneja la plata en centavos enteros (ver docs/contrato-api.yaml).
// Toda conversión a texto para mostrar pasa por aquí.

export interface Dinero {
  centavos: number
  moneda: string
}

export function formatearDinero({ centavos, moneda }: Dinero): string {
  const unidades = Math.trunc(Math.abs(centavos) / 100)
  const resto = String(Math.abs(centavos) % 100).padStart(2, '0')
  const signo = centavos < 0 ? '-' : ''
  return `${signo}${moneda} ${unidades}.${resto}`
}
