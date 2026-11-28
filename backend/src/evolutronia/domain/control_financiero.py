"""Paso 4 del embudo: ¿la compra le cabe al mes? (idea de Chiara: ingresos variables).

Solo informa razones; el veredicto decide qué hacer con ellas.
Ver docs/motor-decisiones.md.
"""

from __future__ import annotations

from evolutronia.domain.models import Dinero, HistorialCompras, Razon, SituacionFinanciera

# Un precio más de 50 % sobre lo habitual en la categoría se considera inusual.
MARGEN_GASTO_INUSUAL_PCT = 50


def revisar_mes(
    precio: Dinero,
    categoria: str,
    situacion: SituacionFinanciera,
    historial: HistorialCompras,
) -> tuple[Razon, ...]:
    razones: list[Razon] = []

    queda = situacion.ingresos_del_mes - situacion.gastado_en_el_mes - precio
    if queda < situacion.obligaciones_reservadas:
        razones.append(
            Razon(
                "COMPROMETE_OBLIGACIONES",
                "Con esta compra no alcanzaría para tus obligaciones del mes "
                "(alquiler, impuestos, emergencia).",
                cumple=False,
            )
        )
    else:
        razones.append(
            Razon("MES_HOLGADO", "Tus obligaciones del mes siguen cubiertas.", cumple=True)
        )

    habitual = historial.precio_habitual_por_categoria.get(categoria)
    if (
        habitual is not None
        and habitual.moneda == precio.moneda
        and precio.centavos * 100 > habitual.centavos * (100 + MARGEN_GASTO_INUSUAL_PCT)
    ):
        razones.append(
            Razon(
                "GASTO_INUSUAL",
                "Es bastante más de lo que sueles pagar en esta categoría.",
                cumple=False,
            )
        )

    return tuple(razones)
