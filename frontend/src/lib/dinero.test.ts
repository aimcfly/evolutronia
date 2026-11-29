import { describe, expect, it } from 'vitest'
import { formatearDinero, parsearMontoACentavos } from './dinero'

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

describe('parsearMontoACentavos', () => {
  it('convierte enteros y decimales con coma o punto a centavos exactos', () => {
    expect(parsearMontoACentavos('100')).toBe(10000)
    expect(parsearMontoACentavos('39,05')).toBe(3905)
    expect(parsearMontoACentavos('39.5')).toBe(3950)
    expect(parsearMontoACentavos('1.234,56')).toBe(123456)
  })

  it('devuelve null ante entradas inválidas o negativas', () => {
    expect(parsearMontoACentavos('')).toBeNull()
    expect(parsearMontoACentavos('-10')).toBeNull()
    expect(parsearMontoACentavos('12,345')).toBeNull()
    expect(parsearMontoACentavos('abc')).toBeNull()
  })
})
