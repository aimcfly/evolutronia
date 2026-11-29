"""Resumen del mes en lenguaje simple: la transparencia del reto en tres o cuatro frases.

Las cifras salen del mapa de la plata (centavos exactos). El texto es plantilla:
ningún modelo inventa números.
"""

from __future__ import annotations

from collections.abc import Iterable

from evolutronia.domain.mapa import TOTAL, Actor, Mapa
from evolutronia.domain.models import Dinero, Razon

AGENTE = {Actor.AGENTE_CON_APROBACION, Actor.AGENTE_AUTORIZACION_PREVIA}


def resumir_mes(mapa: Mapa, alertas: Iterable[Razon] = ()) -> tuple[str, ...]:
    if mapa.total.centavos == 0:
        return ("Este mes todavía no entró plata.",)

    moneda = mapa.total.moneda
    fuentes = [t for t in mapa.tramos if t.destino == TOTAL]
    apartado = sum(
        t.monto.centavos
        for t in mapa.tramos
        if t.origen == TOTAL and t.actor == Actor.REPARTO and not t.destino.startswith("agente:")
    )
    cupo = sum(
        t.monto.centavos
        for t in mapa.tramos
        if t.origen == TOTAL and t.destino.startswith("agente:")
    )
    compras = [t for t in mapa.tramos if t.actor in AGENTE]
    gastado = sum(t.monto.centavos for t in compras)
    aprobadas = sum(1 for t in compras if t.actor == Actor.AGENTE_CON_APROBACION)

    origen = "fuente" if len(fuentes) == 1 else "fuentes"
    entrada = (
        f"Este mes entraron {_fmt(mapa.total.centavos, moneda)} desde {len(fuentes)} {origen}."
    )
    frases = [
        entrada,
        f"Antes de gastar, apartaste {_fmt(apartado, moneda)} para tus obligaciones.",
    ]
    if compras:
        previas = len(compras) - aprobadas
        compra = "compra" if len(compras) == 1 else "compras"
        detalle = f"{aprobadas} aprobadas por ti y {previas} con autorización previa."
        gasto = f"Tu agente gastó {_fmt(gastado, moneda)} de su cupo de {_fmt(cupo, moneda)}"
        frases.append(f"{gasto} en {len(compras)} {compra}: {detalle}")
    else:
        frases.append(f"Tu agente no compró nada; su cupo de {_fmt(cupo, moneda)} sigue intacto.")
    avisos = list(alertas)
    if avisos:
        raros = "cobro raro" if len(avisos) == 1 else "cobros raros"
        frases.append(f"Te avisó de {len(avisos)} {raros}: {avisos[0].texto}")
    return tuple(frases)


def _fmt(centavos: int, moneda: str) -> str:
    d = Dinero(centavos, moneda)
    entero, resto = divmod(d.centavos, 100)
    prefijo = "US$ " if moneda == "USD" else f"{moneda} "
    return f"{prefijo}{entero:,}".replace(",", ".") + f",{resto:02d}"
