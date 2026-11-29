"""Clasificar ingresos y vigilar cobros: el modelo sugiere y el código decide."""

from evolutronia.domain.cobros import Cobro, revisar_cobro
from evolutronia.domain.ingresos import (
    TipoIngreso,
    elegir_tipo,
    plan_segun_tipo,
)
from evolutronia.domain.models import Dinero, PlanReparto, ReglaReparto, TipoAporte

PLAN = PlanReparto(
    reglas=(
        ReglaReparto("alquiler", TipoAporte.FIJO, 50_000),
        ReglaReparto("impuestos", TipoAporte.PORCENTAJE, 15),
        ReglaReparto("emergencia", TipoAporte.PORCENTAJE, 10),
    )
)


def probs(**p: float) -> dict[str, float]:
    base = {t.value: 0.0 for t in TipoIngreso if t != TipoIngreso.SIN_CLASIFICAR}
    return {**base, **p}


# --- Clasificar un ingreso (dos órdenes, umbral y margen) ---


def test_clasifica_si_ambas_ordenes_coinciden_con_confianza() -> None:
    a = probs(reembolso=0.9, pago_de_cliente=0.05)
    b = probs(reembolso=0.85, pago_de_cliente=0.1)

    assert elegir_tipo(a, b) == TipoIngreso.REEMBOLSO


def test_sin_confianza_queda_sin_clasificar() -> None:
    a = probs(reembolso=0.55, pago_de_cliente=0.45)

    assert elegir_tipo(a, a) == TipoIngreso.SIN_CLASIFICAR


def test_si_las_ordenes_no_coinciden_queda_sin_clasificar() -> None:
    a = probs(reembolso=0.8)
    b = probs(prestamo=0.8)

    assert elegir_tipo(a, b) == TipoIngreso.SIN_CLASIFICAR


def test_margen_corto_queda_sin_clasificar() -> None:
    a = probs(reembolso=0.62, prestamo=0.5)

    assert elegir_tipo(a, a) == TipoIngreso.SIN_CLASIFICAR


def test_sin_respuesta_queda_sin_clasificar() -> None:
    assert elegir_tipo(None, None) == TipoIngreso.SIN_CLASIFICAR


# --- Qué cambia en el reparto ---


def test_pago_de_cliente_usa_el_plan_completo() -> None:
    plan, nota = plan_segun_tipo(PLAN, TipoIngreso.PAGO_DE_CLIENTE)

    assert plan == PLAN
    assert nota is None


def test_reembolso_no_reserva_impuestos() -> None:
    plan, nota = plan_segun_tipo(PLAN, TipoIngreso.REEMBOLSO)

    assert [r.alcancia for r in plan.reglas] == ["alquiler", "emergencia"]
    assert nota is not None and "impuestos" in nota


def test_prestamo_y_transferencia_propia_tampoco_reservan_impuestos() -> None:
    for tipo in (TipoIngreso.PRESTAMO, TipoIngreso.TRANSFERENCIA_PROPIA):
        plan, _ = plan_segun_tipo(PLAN, tipo)
        assert "impuestos" not in [r.alcancia for r in plan.reglas]


def test_sin_clasificar_usa_el_plan_completo_por_prudencia() -> None:
    plan, _ = plan_segun_tipo(PLAN, TipoIngreso.SIN_CLASIFICAR)

    assert plan == PLAN


# --- Vigilar cobros ---


def usd(c: int) -> Dinero:
    return Dinero(c)


def test_cobro_duplicado_se_detecta_por_codigo() -> None:
    previos = [Cobro("Netflix", usd(1_500), dia=10)]

    alertas = revisar_cobro(Cobro("netflix ", usd(1_500), dia=11), previos)

    assert "COBRO_DUPLICADO" in {a.codigo for a in alertas}


def test_mismo_comercio_otro_mes_no_es_duplicado() -> None:
    previos = [Cobro("Netflix", usd(1_500), dia=1)]

    alertas = revisar_cobro(Cobro("Netflix", usd(1_500), dia=30), previos)

    assert "COBRO_DUPLICADO" not in {a.codigo for a in alertas}


def test_cobro_mucho_mas_caro_de_lo_habitual() -> None:
    previos = [Cobro("Spotify", usd(1_000), dia=1), Cobro("Spotify", usd(1_000), dia=2)]

    alertas = revisar_cobro(Cobro("Spotify", usd(2_500), dia=20), previos)

    assert "COBRO_INUSUAL" in {a.codigo for a in alertas}


def test_modelo_puede_sumar_alertas_pero_no_quitarlas() -> None:
    previos = [Cobro("Netflix", usd(1_500), dia=10)]

    alertas = revisar_cobro(
        Cobro("Netflix", usd(1_500), dia=11), previos, suscripcion=0.95, sospechoso=0.9
    )
    codigos = {a.codigo for a in alertas}

    assert {"COBRO_DUPLICADO", "MODELO_POSIBLE_SUSCRIPCION", "MODELO_COBRO_SOSPECHOSO"} <= codigos


def test_modelo_con_poca_confianza_no_alerta() -> None:
    alertas = revisar_cobro(Cobro("Tienda X", usd(500), dia=5), [], suscripcion=0.5, sospechoso=0.3)

    assert alertas == ()


def test_cobro_normal_sin_alertas() -> None:
    assert revisar_cobro(Cobro("Mercado", usd(8_000), dia=3), []) == ()
