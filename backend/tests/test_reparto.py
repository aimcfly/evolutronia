"""Reparto de un ingreso en alcancías por prioridad. Ver docs/motor-decisiones.md."""

import pytest

from evolutronia.domain.models import Dinero, PlanReparto, ReglaReparto, TipoAporte
from evolutronia.domain.reparto import repartir, validar_plan

FIJO, PCT = TipoAporte.FIJO, TipoAporte.PORCENTAJE


def usd(dolares: float) -> Dinero:
    return Dinero(round(dolares * 100))


def plan(*reglas: ReglaReparto) -> PlanReparto:
    return PlanReparto(reglas=reglas)


PLAN_DEMO = plan(
    ReglaReparto("alquiler", FIJO, 50_000),
    ReglaReparto("impuestos", PCT, 15),
    ReglaReparto("emergencia", PCT, 10, moneda="USDT"),
    ReglaReparto("agente:ag-1", PCT, 10),
)


def asignado(propuesta, alcancia: str) -> int:
    return next(a.asignado.centavos for a in propuesta.aportes if a.alcancia == alcancia)


def test_ingreso_suficiente_cubre_todo_y_deja_libre_el_resto() -> None:
    p = repartir(usd(1500), PLAN_DEMO)

    assert asignado(p, "alquiler") == 50_000
    assert asignado(p, "impuestos") == 22_500
    assert asignado(p, "emergencia") == 15_000
    assert asignado(p, "agente:ag-1") == 15_000
    assert p.libre == usd(475)
    assert {a.razon.codigo for a in p.aportes} == {"CUBIERTO"}


def test_porcentajes_se_calculan_sobre_el_ingreso_completo() -> None:
    p = repartir(usd(1000), plan(ReglaReparto("a", FIJO, 50_000), ReglaReparto("b", PCT, 50)))

    assert asignado(p, "b") == 50_000  # 50 % de 1000, no de lo que quedó
    assert p.libre == usd(0)


def test_ingreso_menor_que_el_plan_cubre_en_orden() -> None:
    p = repartir(usd(600), PLAN_DEMO)

    assert asignado(p, "alquiler") == 50_000
    assert asignado(p, "impuestos") == 9_000  # pedía 90, quedaban 100
    assert asignado(p, "emergencia") == 1_000  # pedía 60, quedaban 10
    assert asignado(p, "agente:ag-1") == 0
    codigos = [a.razon.codigo for a in p.aportes]
    assert codigos == ["CUBIERTO", "CUBIERTO", "CUBIERTO_PARCIAL", "SIN_FONDOS"]
    assert p.libre == usd(0)


@pytest.mark.parametrize("centavos", [0, 1, 99, 12_345, 59_999, 150_000, 1_000_001])
def test_la_suma_cuadra_al_centavo(centavos: int) -> None:
    p = repartir(Dinero(centavos), PLAN_DEMO)

    total = sum(a.asignado.centavos for a in p.aportes) + p.libre.centavos
    assert total == centavos
    assert all(a.asignado.centavos >= 0 for a in p.aportes)


def test_porcentaje_redondea_hacia_abajo_y_el_centavo_queda_libre() -> None:
    p = repartir(Dinero(999), plan(ReglaReparto("impuestos", PCT, 15)))

    assert asignado(p, "impuestos") == 149  # 149,85 → 149
    assert p.libre == Dinero(850)


def test_plan_vacio_deja_todo_libre() -> None:
    p = repartir(usd(100), plan())

    assert p.aportes == ()
    assert p.libre == usd(100)


def test_alcancia_en_otra_moneda_se_informa_en_la_razon() -> None:
    p = repartir(usd(1500), PLAN_DEMO)

    emergencia = next(a for a in p.aportes if a.alcancia == "emergencia")
    assert emergencia.moneda_destino == "USDT"
    assert "USDT" in emergencia.razon.texto


def test_plan_con_porcentajes_sobre_100_se_rechaza() -> None:
    malo = plan(ReglaReparto("a", PCT, 60), ReglaReparto("b", PCT, 50))

    with pytest.raises(ValueError, match="100"):
        validar_plan(malo)


def test_plan_con_valores_negativos_se_rechaza() -> None:
    with pytest.raises(ValueError):
        validar_plan(plan(ReglaReparto("a", FIJO, -1)))


def test_plan_con_alcancia_repetida_se_rechaza() -> None:
    with pytest.raises(ValueError, match="repetida"):
        validar_plan(plan(ReglaReparto("a", FIJO, 1), ReglaReparto("a", PCT, 5)))


def test_plan_valido_pasa() -> None:
    validar_plan(PLAN_DEMO)


def test_repartir_valida_el_plan() -> None:
    with pytest.raises(ValueError):
        repartir(usd(100), plan(ReglaReparto("a", PCT, 101)))


# --- Monto fijo: se cubre una vez por mes, no en cada ingreso ---


def test_fijo_ya_cubierto_en_el_mes_no_se_pide_otra_vez() -> None:
    p = repartir(usd(1000), PLAN_DEMO, ya_cubierto={"alquiler": 50_000})

    assert asignado(p, "alquiler") == 0
    assert asignado(p, "impuestos") == 15_000


def test_fijo_cubierto_en_parte_pide_solo_lo_que_falta() -> None:
    p = repartir(usd(1000), PLAN_DEMO, ya_cubierto={"alquiler": 30_000})

    assert asignado(p, "alquiler") == 20_000


def test_fijo_cubierto_no_afecta_a_los_porcentajes() -> None:
    p = repartir(usd(1000), PLAN_DEMO, ya_cubierto={"impuestos": 999_999})

    assert asignado(p, "impuestos") == 15_000
