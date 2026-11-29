"""API de finanzas: plan de reparto, ingresos, ejecución del reparto y mapa de la plata."""

from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app
from evolutronia.adapters.outbound.belo.simulado import SimulatedBeloGateway
from evolutronia.domain.models import Dinero


def usd(centavos: int) -> dict:
    return {"centavos": centavos, "moneda": "USD"}


PLAN = {
    "reglas": [
        {"alcancia": "alquiler", "tipo": "FIJO", "valor": 50_000},
        {"alcancia": "impuestos", "tipo": "PORCENTAJE", "valor": 15},
        {"alcancia": "emergencia", "tipo": "PORCENTAJE", "valor": 10, "moneda": "USDT"},
    ]
}


def cliente(saldo: int = 200_000):
    app = crear_app(belo=SimulatedBeloGateway(Dinero(saldo, "USD")))
    return TestClient(app), app


def test_finanzas_arranca_sin_plan() -> None:
    c, _ = cliente()

    r = c.get("/api/finanzas")

    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["plan"] == {"reglas": []}
    assert cuerpo["libre"] == usd(200_000)
    assert cuerpo["ingresos_del_mes"] == usd(0)


def test_guardar_plan_valido() -> None:
    c, _ = cliente()

    r = c.put("/api/finanzas/plan", json=PLAN)

    assert r.status_code == 200
    reglas = r.json()["plan"]["reglas"]
    assert [x["alcancia"] for x in reglas] == ["alquiler", "impuestos", "emergencia"]
    assert reglas[2]["moneda"] == "USDT"
    assert {a["nombre"] for a in r.json()["alcancias"]} == {"alquiler", "impuestos", "emergencia"}


def test_plan_con_porcentajes_sobre_100_se_rechaza() -> None:
    c, _ = cliente()
    malo = {
        "reglas": [
            {"alcancia": "a", "tipo": "PORCENTAJE", "valor": 60},
            {"alcancia": "b", "tipo": "PORCENTAJE", "valor": 50},
        ]
    }

    r = c.put("/api/finanzas/plan", json=malo)

    assert r.status_code == 422
    assert r.json()["error"]["codigo"] == "PLAN_INVALIDO"


def test_plan_con_campos_raros_se_rechaza() -> None:
    c, _ = cliente()

    r = c.put(
        "/api/finanzas/plan", json={"reglas": [{"alcancia": "a", "tipo": "OTRO", "valor": 1}]}
    )

    assert r.status_code == 422


def test_ingreso_devuelve_propuesta_y_operacion_pendiente_sin_mover_plata() -> None:
    c, _ = cliente()
    c.put("/api/finanzas/plan", json=PLAN)

    r = c.post(
        "/api/finanzas/ingresos", json={"monto": usd(150_000), "concepto": "Cliente de Chile"}
    )

    assert r.status_code == 201
    p = r.json()
    assert p["ingreso"] == usd(150_000)
    asignado = {a["alcancia"]: a["asignado"]["centavos"] for a in p["aportes"]}
    assert asignado == {"alquiler": 50_000, "impuestos": 22_500, "emergencia": 15_000}
    assert p["libre"] == usd(62_500)
    assert p["operacion"]["tipo"] == "REPARTO"
    assert p["operacion"]["estado"] == "PENDIENTE"
    assert p["explicacion"]
    # Proponer no mueve plata.
    assert c.get("/api/finanzas").json()["libre"] == usd(200_000)
    assert c.get("/api/finanzas").json()["ingresos_del_mes"] == usd(150_000)


def test_ingreso_sin_monto_positivo_se_rechaza() -> None:
    c, _ = cliente()

    r = c.post("/api/finanzas/ingresos", json={"monto": usd(0), "concepto": "nada"})

    assert r.status_code == 422


def test_ejecutar_reparto_mueve_a_las_alcancias_una_sola_vez() -> None:
    c, app = cliente()
    c.put("/api/finanzas/plan", json=PLAN)
    op = c.post(
        "/api/finanzas/ingresos", json={"monto": usd(150_000), "concepto": "PayPal"}
    ).json()["operacion"]["id"]
    servicio = app.state.finanzas

    servicio.ejecutar_reparto(op)
    servicio.ejecutar_reparto(op)  # repetir no mueve dos veces

    f = c.get("/api/finanzas").json()
    saldos = {a["nombre"]: a["saldo"]["centavos"] for a in f["alcancias"]}
    assert saldos == {"alquiler": 50_000, "impuestos": 22_500, "emergencia": 15_000}
    assert f["libre"] == usd(200_000 - 87_500)


def test_mapa_muestra_entradas_reparto_y_libre() -> None:
    c, app = cliente()
    c.put("/api/finanzas/plan", json=PLAN)
    op = c.post(
        "/api/finanzas/ingresos", json={"monto": usd(100_000), "concepto": "PayPal"}
    ).json()["operacion"]["id"]
    c.post("/api/finanzas/ingresos", json={"monto": usd(50_000), "concepto": "Wise"})
    app.state.finanzas.ejecutar_reparto(op)

    r = c.get("/api/finanzas/mapa")

    assert r.status_code == 200
    m = r.json()
    assert m["total"] == usd(150_000)
    tramos = {(t["origen"], t["destino"]): t for t in m["tramos"]}
    assert tramos[("PayPal", "Ingresos del mes")]["porcentaje"] == 66.7
    assert tramos[("Ingresos del mes", "alquiler")]["actor"] == "REPARTO"
    assert ("Ingresos del mes", "Libre") in tramos


def test_mapa_vacio_sin_ingresos() -> None:
    c, _ = cliente()

    r = c.get("/api/finanzas/mapa")

    assert r.status_code == 200
    assert r.json() == {"total": usd(0), "tramos": []}


def test_ingreso_con_tipo_reembolso_no_reserva_impuestos() -> None:
    c, _ = cliente()
    c.put("/api/finanzas/plan", json=PLAN)

    p = c.post(
        "/api/finanzas/ingresos",
        json={"monto": usd(100_000), "concepto": "Devolución Amazon", "tipo": "reembolso"},
    ).json()

    assert p["tipo_ingreso"] == "reembolso"
    assert p["origen_tipo"] == "persona"
    assert "impuestos" not in {a["alcancia"] for a in p["aportes"]}
    assert "no se reservan impuestos" in p["explicacion"]


def test_ingreso_sin_tipo_ni_modelo_queda_sin_clasificar_con_plan_completo() -> None:
    c, _ = cliente()
    c.put("/api/finanzas/plan", json=PLAN)

    p = c.post("/api/finanzas/ingresos", json={"monto": usd(100_000), "concepto": "PayPal"}).json()

    assert p["tipo_ingreso"] == "sin_clasificar"
    assert "impuestos" in {a["alcancia"] for a in p["aportes"]}


def test_cobro_duplicado_aparece_como_alerta() -> None:
    from evolutronia.domain.mapa import Actor

    c, app = cliente()
    c.put(
        "/api/finanzas/plan",
        json={"reglas": [{"alcancia": "agente:ag-1", "tipo": "FIJO", "valor": 10_000}]},
    )
    op = c.post("/api/finanzas/ingresos", json={"monto": usd(50_000), "concepto": "PayPal"}).json()
    app.state.finanzas.ejecutar_reparto(op["operacion"]["id"])
    for _ in range(2):
        app.state.finanzas.registrar_gasto(
            "agente:ag-1",
            "Suscripción de diseño",
            Dinero(1_200, "USD"),
            Actor.AGENTE_AUTORIZACION_PREVIA,
        )

    alertas = c.get("/api/finanzas").json()["alertas"]

    assert [a["codigo"] for a in alertas] == ["COBRO_DUPLICADO"]


# --- Revisión de Codex: vigencia, moneda y fijo mensual ---


def test_reparto_vencido_no_se_ejecuta() -> None:
    from dataclasses import replace
    from datetime import UTC, datetime, timedelta

    import pytest

    from evolutronia.application.finanzas import FinanzasError

    c, app = cliente()
    c.put("/api/finanzas/plan", json=PLAN)
    op = c.post("/api/finanzas/ingresos", json={"monto": usd(100_000), "concepto": "PayPal"}).json()
    s = app.state.finanzas
    r = s._repartos[op["operacion"]["id"]]  # noqa: SLF001 — se fuerza el vencimiento
    r.operacion = replace(r.operacion, vence_en=datetime.now(UTC) - timedelta(minutes=1))

    with pytest.raises(FinanzasError) as e:
        s.ejecutar_reparto(op["operacion"]["id"])

    assert e.value.code == "OPERACION_VENCIDA"
    assert c.get("/api/finanzas").json()["libre"] == usd(200_000)


def test_ingreso_en_otra_moneda_se_rechaza() -> None:
    c, _ = cliente()

    r = c.post(
        "/api/finanzas/ingresos",
        json={"monto": {"centavos": 100, "moneda": "EUR"}, "concepto": "x"},
    )

    assert r.status_code == 422
    assert r.json()["error"]["codigo"] == "MONEDA_INVALIDA"


def test_alquiler_fijo_se_cubre_una_vez_en_el_mes() -> None:
    c, app = cliente()
    c.put(
        "/api/finanzas/plan",
        json={"reglas": [{"alcancia": "alquiler", "tipo": "FIJO", "valor": 50_000}]},
    )
    for concepto in ("PayPal", "Wise"):
        op = c.post(
            "/api/finanzas/ingresos", json={"monto": usd(60_000), "concepto": concepto}
        ).json()
        app.state.finanzas.ejecutar_reparto(op["operacion"]["id"])

    saldos = {
        a["nombre"]: a["saldo"]["centavos"] for a in c.get("/api/finanzas").json()["alcancias"]
    }

    assert saldos["alquiler"] == 50_000
