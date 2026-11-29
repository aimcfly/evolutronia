import type { ReactNode } from 'react'

export type NombreIcono =
  'inicio' | 'agente' | 'compra' | 'bandeja' | 'finanzas' | 'historial' | 'venta'

const trazos: Record<NombreIcono, ReactNode> = {
  inicio: (
    <>
      <path d="M3 10.5 12 3l9 7.5" />
      <path d="M5.5 9.5V20h13V9.5" />
    </>
  ),
  agente: (
    <>
      <rect x="4" y="7" width="16" height="12" rx="3" />
      <path d="M12 3v4" />
      <circle cx="9" cy="13" r="1" fill="currentColor" stroke="none" />
      <circle cx="15" cy="13" r="1" fill="currentColor" stroke="none" />
    </>
  ),
  compra: (
    <>
      <path d="M5 7h14l-1.5 11h-11L5 7Z" />
      <path d="M9 7V6a3 3 0 0 1 6 0v1" />
    </>
  ),
  bandeja: (
    <>
      <path d="M4 13V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v7" />
      <path d="M4 13h4.5l1.5 2.5h4l1.5-2.5H20v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-5Z" />
    </>
  ),
  finanzas: (
    <>
      <path d="M4 18h16" />
      <path d="M6 15V9" />
      <path d="M12 15V5" />
      <path d="M18 15v-4" />
    </>
  ),
  historial: (
    <>
      <circle cx="12" cy="12" r="8" />
      <path d="M12 8v4l2.8 1.8" />
    </>
  ),
  venta: (
    <>
      <path d="M4 10.5V5a1 1 0 0 1 1-1h5.5l8.5 8.5-6.5 6.5L4 10.5Z" />
      <circle cx="8.5" cy="8.5" r="1.2" fill="currentColor" stroke="none" />
    </>
  ),
}

export function Icono({ nombre }: { nombre: NombreIcono }) {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {trazos[nombre]}
    </svg>
  )
}

export function MarcaBelo() {
  return (
    <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <rect width="28" height="28" rx="8" fill="#8466ff" />
      <path
        d="M8.5 15.2c1.4 2.4 3.4 3.6 5.5 3.6s4.1-1.2 5.5-3.6"
        stroke="#2ef2b3"
        strokeWidth="2.3"
        strokeLinecap="round"
      />
      <circle cx="10.2" cy="10.5" r="1.4" fill="#ffffff" />
      <circle cx="17.8" cy="10.5" r="1.4" fill="#ffffff" />
    </svg>
  )
}
