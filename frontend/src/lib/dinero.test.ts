import { describe, expect, it } from 'vitest'
import { formatearDinero } from './dinero'

describe('formatearDinero', () => {
  it('muestra centavos enteros como unidades con dos decimales', () => {
    expect(formatearDinero({ centavos: 10000, moneda: 'USD' })).toBe('USD 100.00')
    expect(formatearDinero({ centavos: 3905, moneda: 'USD' })).toBe('USD 39.05')
  })

  it('conserva el signo en montos negativos', () => {
    expect(formatearDinero({ centavos: -250, moneda: 'USD' })).toBe('-USD 2.50')
  })
})
