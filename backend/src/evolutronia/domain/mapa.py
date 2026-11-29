"""Mapa de la plata: de dónde entró, a qué alcancía fue, en qué terminó y quién la movió.

Devuelve nodos y tramos listos para dibujar un diagrama de flujo (Sankey):
entradas → «Ingresos del mes» → alcancías y «Libre» → gastos y «sin usar».
Cada nivel suma exactamente lo que entra (centavos enteros). El porcentaje de
cada tramo es sobre su origen y solo sirve para mostrar; la plata nunca se
calcula con él. Ver docs/conceptos/mapa-de-la-plata.md.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

from evolutronia.domain.models import Dinero

TOTAL = "Ingresos del mes"
LIBRE = "Libre"


class Actor(StrEnum):
    """Quién movió la plata: es el color de cada tramo en la pantalla."""

    PERSONA = "PERSONA"
    AGENTE_CON_APROBACION = "AGENTE_CON_APROBACION"
    AGENTE_AUTORIZACION_PREVIA = "AGENTE_AUTORIZACION_PREVIA"
    REPARTO = "REPARTO"  # el reparto aprobado por la persona
    SIN_MOVER = "SIN_MOVER"  # lo que sigue guardado


@dataclass(frozen=True)
class Entrada:
    fuente: str  # "PayPal", "Cliente de Chile", una venta...
    monto: Dinero


@dataclass(frozen=True)
class Gasto:
    alcancia: str  # de dónde salió la plata
    destino: str  # en qué se gastó
    monto: Dinero
    actor: Actor


@dataclass(frozen=True)
class Tramo:
    origen: str
    destino: str
    monto: Dinero
    porcentaje: float  # del origen, con un decimal; solo para mostrar
    actor: Actor


@dataclass(frozen=True)
class Mapa:
    total: Dinero
    tramos: tuple[Tramo, ...]


def mapa_de_la_plata(
    entradas: Iterable[Entrada],
    asignado: Mapping[str, Dinero],
    gastos: Iterable[Gasto],
) -> Mapa:
    entradas = list(entradas)
    gastos = list(gastos)
    moneda = entradas[0].monto.moneda if entradas else "USD"
    total = sum((e.monto.centavos for e in entradas), 0)
    tramos: list[Tramo] = []

    for e in entradas:
        _agregar(tramos, e.fuente, TOTAL, e.monto.centavos, total, moneda, Actor.PERSONA)

    total_asignado = sum(d.centavos for d in asignado.values())
    if total_asignado > total:
        raise ValueError("Se asignó a las alcancías más plata de la que entró en el mes.")
    for alcancia, monto in asignado.items():
        _agregar(tramos, TOTAL, alcancia, monto.centavos, total, moneda, Actor.REPARTO)
    _agregar(tramos, TOTAL, LIBRE, total - total_asignado, total, moneda, Actor.SIN_MOVER)

    gastado: dict[str, int] = {}
    for g in gastos:
        if g.alcancia not in asignado:
            raise ValueError(f"El gasto «{g.destino}» sale de «{g.alcancia}», que no existe.")
        gastado[g.alcancia] = gastado.get(g.alcancia, 0) + g.monto.centavos
    for alcancia, monto in asignado.items():
        if gastado.get(alcancia, 0) > monto.centavos:
            raise ValueError(f"En «{alcancia}» se gastó más de lo que tenía asignado.")

    # Gastos repetidos al mismo destino (ej. una suscripción cobrada dos veces) van en un tramo.
    juntos: dict[tuple[str, str, Actor], int] = {}
    for g in gastos:
        llave = (g.alcancia, g.destino, g.actor)
        juntos[llave] = juntos.get(llave, 0) + g.monto.centavos
    for (alcancia, destino, actor), centavos in juntos.items():
        base = asignado[alcancia].centavos
        _agregar(tramos, alcancia, destino, centavos, base, moneda, actor)
    for alcancia, monto in asignado.items():
        queda = monto.centavos - gastado.get(alcancia, 0)
        _agregar(
            tramos,
            alcancia,
            f"{alcancia} · sin usar",
            queda,
            monto.centavos,
            moneda,
            Actor.SIN_MOVER,
        )

    return Mapa(total=Dinero(total, moneda), tramos=tuple(tramos))


def _agregar(
    tramos: list[Tramo],
    origen: str,
    destino: str,
    centavos: int,
    base: int,
    moneda: str,
    actor: Actor,
) -> None:
    if centavos <= 0:
        return
    tramos.append(Tramo(origen, destino, Dinero(centavos, moneda), _pct(centavos, base), actor))


def _pct(parte: int, base: int) -> float:
    """Porcentaje con un decimal, redondeado a la mitad hacia arriba, con enteros."""
    decimas = (parte * 2000 + base) // (2 * base)
    return decimas / 10
