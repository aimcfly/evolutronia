export const CLAVE_PORTADA_VISTA = 'evolutronia-portada-vista'

/** Decide si mostrar la portada: la primera visita a «/», o siempre con ?portada. */
export function debeMostrarPortada(): boolean {
  const params = new URLSearchParams(window.location.search)
  if (params.has('portada')) return true
  if (window.location.pathname !== '/') return false
  try {
    return window.localStorage.getItem(CLAVE_PORTADA_VISTA) !== '1'
  } catch {
    return true
  }
}
