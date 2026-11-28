import { describe, expect, it } from 'vitest'
import { formatearDinero } from './dinero'

describe('formatearDinero', () => {
  it('formatea dólares con prefijo US$, separador de miles y coma decimal', () => {
    expect(formatearDinero({ centavos: 10000, moneda: 'USD' })).toBe('US$ 100,00')
    expect(formatearDinero({ centavos: 3905, moneda: 'USD' })).toBe('US$ 39,05')
    expect(formatearDinero({ centavos: 123456, moneda: 'USD' })).toBe('US$ 1.234,56')
  })

  it('conserva el código en otras monedas y el signo en montos negativos', () => {
    expect(formatearDinero({ centavos: 25000, moneda: 'USDT' })).toBe('USDT 250,00')
    expect(formatearDinero({ centavos: -250, moneda: 'USD' })).toBe('-US$ 2,50')
  })

  it('rechaza centavos que no sean enteros', () => {
    expect(() => formatearDinero({ centavos: 10.5, moneda: 'USD' })).toThrow(RangeError)
  })
})
