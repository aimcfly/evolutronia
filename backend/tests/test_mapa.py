"""Mapa de la plata. Ver docs/conceptos/mapa-de-la-plata.md."""

import pytest

from evolutronia.domain.mapa import Actor, Entrada, Gasto, mapa_de_la_plata
from evolutronia.domain.models import Dinero


def usd(dolares: float) -> Dinero:
    return Dinero(round(dolares * 100))


ENTRADAS = [
    Entrada("PayPal", usd(600)),
    Entrada("Cliente de Chile", usd(525)),
    Entrada("Wise", usd(375)),
]
ASIGNADO = {
    "alquiler": usd(500),
    "impuestos": usd(225),
    "emergencia": usd(150),
    "agente:ag-1": usd(150),
}
GASTOS = [
    Gasto("agente:ag-1", "Cargador 65 W", usd(39.05), Actor.AGENTE_CON_APROBACION),
    Gasto("agente:ag-1", "Componentes", usd(18.40), Actor.AGENTE_AUTORIZACION_PREVIA),
]


def tramo(mapa, origen: str, destino: str):
    return next(t for t in mapa.tramos if t.origen == origen and t.destino == destino)


def test_las_entradas_van_al_total_con_su_porcentaje() -> None:
    m = mapa_de_la_plata(ENTRADAS, ASIGNADO, GASTOS)

    assert m.total == usd(1500)
    assert tramo(m, "PayPal", "Ingresos del mes").porcentaje == 40.0
    assert tramo(m, "Wise", "Ingresos del mes").porcentaje == 25.0


def test_el_total_se_reparte_en_alcancias_y_lo_libre() -> None:
    m = mapa_de_la_plata(ENTRADAS, ASIGNADO, GASTOS)

    assert tramo(m, "Ingresos del mes", "alquiler").porcentaje == 33.3
    assert tramo(m, "Ingresos del mes", "Libre").monto == usd(475)


def test_los_gastos_salen_de_su_alcancia_con_quien_los_movio() -> None:
    m = mapa_de_la_plata(ENTRADAS, ASIGNADO, GASTOS)

    t = tramo(m, "agente:ag-1", "Cargador 65 W")
    assert t.actor == Actor.AGENTE_CON_APROBACION
    assert t.porcentaje == 26.0  # 39,05 de 150


def test_lo_que_no_se_gasto_queda_como_sin_usar() -> None:
    m = mapa_de_la_plata(ENTRADAS, ASIGNADO, GASTOS)

    assert tramo(m, "agente:ag-1", "agente:ag-1 · sin usar").monto == usd(92.55)


def test_cada_nivel_suma_exactamente_lo_que_entra() -> None:
    m = mapa_de_la_plata(ENTRADAS, ASIGNADO, GASTOS)

    def sale(nodo: str) -> int:
        return sum(t.monto.centavos for t in m.tramos if t.origen == nodo)

    def entra(nodo: str) -> int:
        return sum(t.monto.centavos for t in m.tramos if t.destino == nodo)

    assert sale("Ingresos del mes") == entra("Ingresos del mes") == 150_000
    for alcancia, monto in ASIGNADO.items():
        assert sale(alcancia) == entra(alcancia) == monto.centavos


def test_alcancia_sin_gastos_queda_entera_sin_usar() -> None:
    m = mapa_de_la_plata(ENTRADAS, ASIGNADO, [])

    assert tramo(m, "alquiler", "alquiler · sin usar").porcentaje == 100.0


def test_alcancia_vacia_no_genera_tramos_en_cero() -> None:
    m = mapa_de_la_plata(ENTRADAS, {**ASIGNADO, "viajes": usd(0)}, [])

    assert all(t.monto.centavos > 0 for t in m.tramos)


def test_gastar_mas_de_lo_asignado_es_un_error() -> None:
    with pytest.raises(ValueError, match="agente:ag-1"):
        mapa_de_la_plata(ENTRADAS, ASIGNADO, [Gasto("agente:ag-1", "X", usd(151), Actor.PERSONA)])


def test_asignar_mas_de_lo_que_entro_es_un_error() -> None:
    with pytest.raises(ValueError):
        mapa_de_la_plata([Entrada("PayPal", usd(100))], {"alquiler": usd(101)}, [])


def test_gasto_de_una_alcancia_que_no_existe_es_un_error() -> None:
    with pytest.raises(ValueError, match="viajes"):
        mapa_de_la_plata(ENTRADAS, ASIGNADO, [Gasto("viajes", "X", usd(1), Actor.PERSONA)])


def test_mes_sin_ingresos_da_un_mapa_vacio() -> None:
    m = mapa_de_la_plata([], {}, [])

    assert m.total == Dinero(0)
    assert m.tramos == ()


def test_gastos_repetidos_al_mismo_destino_se_suman_en_un_tramo() -> None:
    dos = [
        Gasto("agente:ag-1", "Suscripción", usd(12), Actor.AGENTE_AUTORIZACION_PREVIA),
        Gasto("agente:ag-1", "Suscripción", usd(12), Actor.AGENTE_AUTORIZACION_PREVIA),
    ]

    m = mapa_de_la_plata(ENTRADAS, ASIGNADO, dos)

    assert tramo(m, "agente:ag-1", "Suscripción").monto == usd(24)
    assert [t.destino for t in m.tramos].count("Suscripción") == 1
