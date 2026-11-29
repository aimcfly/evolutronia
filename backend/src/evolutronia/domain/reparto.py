"""Reparto de un ingreso en alcancías, por orden de prioridad.

- El orden del plan es la prioridad: se cubre de arriba hacia abajo.
- Los porcentajes se calculan sobre el ingreso completo y se redondean hacia
  abajo; el centavo que sobra queda libre.
- Cada alcancía puede guardarse en otra moneda (ej. el colchón en USDT). Aquí
  solo se informa; la conversión la hace el gateway de Belo al ejecutar.
- La suma de lo asignado más lo libre es exactamente el ingreso.
- Proponer no mueve plata: el reparto siempre pide aprobación.

Ver docs/motor-decisiones.md.
"""

from __future__ import annotations

from collections.abc import Mapping

from evolutronia.domain.models import (
    AporteReparto,
    Dinero,
    PlanReparto,
    PropuestaReparto,
    Razon,
    TipoAporte,
)


def validar_plan(plan: PlanReparto) -> None:
    """Rechaza planes imposibles al guardarlos. Lanza ValueError con el motivo."""
    vistas: set[str] = set()
    suma_pct = 0
    for regla in plan.reglas:
        if regla.alcancia in vistas:
            raise ValueError(f"La alcancía «{regla.alcancia}» está repetida en el plan.")
        vistas.add(regla.alcancia)
        if regla.valor < 0:
            raise ValueError(f"El valor de «{regla.alcancia}» no puede ser negativo.")
        if regla.tipo == TipoAporte.PORCENTAJE:
            if regla.valor > 100:
                raise ValueError(f"«{regla.alcancia}» pide más del 100 % del ingreso.")
            suma_pct += regla.valor
    if suma_pct > 100:
        raise ValueError(f"Los porcentajes del plan suman {suma_pct} %, más de 100 %.")


def repartir(
    ingreso: Dinero, plan: PlanReparto, ya_cubierto: Mapping[str, int] | None = None
) -> PropuestaReparto:
    """`ya_cubierto`: centavos que cada alcancía ya recibió en el mes. Un monto FIJO
    es una meta mensual: solo se pide lo que falta para cubrirla."""
    validar_plan(plan)
    cubierto = ya_cubierto or {}
    restante = ingreso.centavos
    aportes: list[AporteReparto] = []

    for regla in plan.reglas:
        if regla.tipo == TipoAporte.FIJO:
            pedido = max(0, regla.valor - cubierto.get(regla.alcancia, 0))
        else:
            pedido = ingreso.centavos * regla.valor // 100
        asignado = min(pedido, restante)
        restante -= asignado

        moneda_destino = regla.moneda if regla.moneda and regla.moneda != ingreso.moneda else None
        razon = _razon(regla.alcancia, pedido, asignado, ingreso.moneda, moneda_destino)
        aportes.append(
            AporteReparto(
                alcancia=regla.alcancia,
                pedido=Dinero(pedido, ingreso.moneda),
                asignado=Dinero(asignado, ingreso.moneda),
                razon=razon,
                moneda_destino=moneda_destino,
            )
        )

    return PropuestaReparto(
        ingreso=ingreso,
        aportes=tuple(aportes),
        libre=Dinero(restante, ingreso.moneda),
    )


def _razon(
    alcancia: str, pedido: int, asignado: int, moneda: str, moneda_destino: str | None
) -> Razon:
    destino = f" y se guarda en {moneda_destino}" if moneda_destino else ""
    if asignado == pedido:
        return Razon("CUBIERTO", f"{alcancia}: cubierta completa{destino}.", cumple=True)
    if asignado > 0:
        return Razon(
            "CUBIERTO_PARCIAL",
            f"{alcancia}: solo alcanzó {_fmt(asignado, moneda)} de "
            f"{_fmt(pedido, moneda)}{destino}.",
            cumple=False,
        )
    return Razon(
        "SIN_FONDOS",
        f"{alcancia}: no alcanzó; faltan {_fmt(pedido, moneda)}.",
        cumple=False,
    )


def _fmt(centavos: int, moneda: str) -> str:
    entero, resto = divmod(centavos, 100)
    prefijo = "US$" if moneda == "USD" else f"{moneda} "
    return f"{prefijo}{entero:,}".replace(",", ".") + f",{resto:02d}"
