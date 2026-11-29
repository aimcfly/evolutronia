"""Tipo de un ingreso y su efecto en el reparto (docs/consultas-modelo-decision.md, consulta 2).

El modelo sugiere el tipo a partir del concepto, preguntado dos veces con las
opciones en orden inverso. Solo se acepta si las dos órdenes coinciden, con
confianza ≥ 0,6 y margen ≥ 0,2; si no, «sin clasificar» y la persona elige.
El reparto siempre pide aprobación, así que una sugerencia equivocada no mueve plata.
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum

from evolutronia.domain.models import PlanReparto

CONFIANZA_MINIMA = 0.6
MARGEN_MINIMO = 0.2


class TipoIngreso(StrEnum):
    PAGO_DE_CLIENTE = "pago_de_cliente"
    REEMBOLSO = "reembolso"
    PRESTAMO = "prestamo"
    TRANSFERENCIA_PROPIA = "transferencia_propia"
    OTRO = "otro"
    SIN_CLASIFICAR = "sin_clasificar"


# Lo que no es una ganancia nueva no reserva impuestos.
NO_RESERVAN_IMPUESTOS = {
    TipoIngreso.REEMBOLSO,
    TipoIngreso.PRESTAMO,
    TipoIngreso.TRANSFERENCIA_PROPIA,
}


def elegir_tipo(
    orden_a: Mapping[str, float] | None, orden_b: Mapping[str, float] | None
) -> TipoIngreso:
    if not orden_a or not orden_b:
        return TipoIngreso.SIN_CLASIFICAR
    tipo_a, conf_a, margen_a = _mejor(orden_a)
    tipo_b, conf_b, margen_b = _mejor(orden_b)
    if tipo_a != tipo_b:
        return TipoIngreso.SIN_CLASIFICAR
    if min(conf_a, conf_b) < CONFIANZA_MINIMA or min(margen_a, margen_b) < MARGEN_MINIMO:
        return TipoIngreso.SIN_CLASIFICAR
    try:
        return TipoIngreso(tipo_a)
    except ValueError:
        return TipoIngreso.SIN_CLASIFICAR


def plan_segun_tipo(plan: PlanReparto, tipo: TipoIngreso) -> tuple[PlanReparto, str | None]:
    """Quita la reserva de impuestos cuando el ingreso no es una ganancia nueva."""
    if tipo not in NO_RESERVAN_IMPUESTOS:
        return plan, None
    reglas = tuple(r for r in plan.reglas if "impuesto" not in r.alcancia.casefold())
    if len(reglas) == len(plan.reglas):
        return plan, None
    nombre = {
        TipoIngreso.REEMBOLSO: "un reembolso",
        TipoIngreso.PRESTAMO: "un préstamo",
        TipoIngreso.TRANSFERENCIA_PROPIA: "una transferencia entre tus cuentas",
    }[tipo]
    return PlanReparto(reglas=reglas), f"Como es {nombre}, no se reservan impuestos."


def _mejor(probabilidades: Mapping[str, float]) -> tuple[str, float, float]:
    orden = sorted(probabilidades.items(), key=lambda kv: kv[1], reverse=True)
    primero = orden[0]
    segundo = orden[1][1] if len(orden) > 1 else 0.0
    return primero[0], primero[1], primero[1] - segundo
