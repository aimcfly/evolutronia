"""Vigilar cobros: avisa de un cobro raro. Solo alerta; nunca bloquea ni mueve plata.

Lo comprobable lo decide el código (duplicado, monto fuera de lo habitual). El
modelo de decisión puede sumar dos señales sobre el concepto (¿parece una
suscripción?, ¿parece un cobro no reconocible?), pero nunca quitar una alerta.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from evolutronia.domain.models import Dinero, Razon

DIAS_DUPLICADO = 3
FACTOR_INUSUAL_PCT = 150  # más de 1,5 veces el promedio del mismo comercio
UMBRAL_SUSCRIPCION = 0.85
UMBRAL_SOSPECHOSO = 0.70


@dataclass(frozen=True)
class Cobro:
    concepto: str
    monto: Dinero
    dia: int  # día del mes; basta para el MVP


def revisar_cobro(
    cobro: Cobro,
    previos: Iterable[Cobro],
    *,
    suscripcion: float | None = None,
    sospechoso: float | None = None,
) -> tuple[Razon, ...]:
    alertas: list[Razon] = []
    nombre = _norm(cobro.concepto)
    mismos = [
        p for p in previos if _norm(p.concepto) == nombre and p.monto.moneda == cobro.monto.moneda
    ]

    if any(p.monto == cobro.monto and abs(p.dia - cobro.dia) <= DIAS_DUPLICADO for p in mismos):
        alertas.append(
            Razon(
                "COBRO_DUPLICADO",
                f"{cobro.concepto.strip()} te cobró lo mismo dos veces en pocos días.",
                cumple=False,
            )
        )

    if mismos:
        promedio = sum(p.monto.centavos for p in mismos) // len(mismos)
        if promedio and cobro.monto.centavos * 100 > promedio * FACTOR_INUSUAL_PCT:
            alertas.append(
                Razon(
                    "COBRO_INUSUAL",
                    f"{cobro.concepto.strip()} te cobró bastante más de lo habitual.",
                    cumple=False,
                )
            )

    if suscripcion is not None and suscripcion >= UMBRAL_SUSCRIPCION:
        alertas.append(
            Razon(
                "MODELO_POSIBLE_SUSCRIPCION",
                f"{cobro.concepto.strip()} parece una suscripción: revisa si la sigues usando.",
                cumple=False,
            )
        )
    if sospechoso is not None and sospechoso >= UMBRAL_SOSPECHOSO:
        alertas.append(
            Razon(
                "MODELO_COBRO_SOSPECHOSO",
                f"No reconozco bien «{cobro.concepto.strip()}». ¿Lo hiciste tú?",
                cumple=False,
            )
        )
    return tuple(alertas)


def _norm(texto: str) -> str:
    return " ".join(texto.casefold().split())
