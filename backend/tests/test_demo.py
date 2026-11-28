"""Modo demostración: el mes de ejemplo cuadra en todas las vistas y se puede reiniciar."""

import pytest
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    app = crear_app()
    return TestClient(app), app


def test_sin_modo_demo_no_hay_reinicio(monkeypatch) -> None:
    monkeypatch.delenv("EVOLUTRONIA_DEMO", raising=False)
    c = TestClient(crear_app())

    assert c.post("/api/demo/reiniciar").status_code == 404


def test_el_mes_de_ejemplo_cuadra_entre_mapa_alcancias_y_cupo(demo) -> None:
    c, app = demo
    f = c.get("/api/finanzas").json()
    m = c.get("/api/finanzas/mapa").json()
    agente = app.state.demo.agente_id

    assert m["total"]["centavos"] == 180_000
    saldos = {a["nombre"]: a["saldo"]["centavos"] for a in f["alcancias"]}
    tramos = {(t["origen"], t["destino"]): t["monto"]["centavos"] for t in m["tramos"]}
    assert saldos["alquiler"] == tramos[("Ingresos del mes", "alquiler")] == 50_400
    cupo = tramos[("Ingresos del mes", f"agente:{agente}")]
    gastado = sum(
        v for (o, d), v in tramos.items() if o == f"agente:{agente}" and "sin usar" not in d
    )
    assert saldos[f"agente:{agente}"] == cupo - gastado
    cuenta = c.get(f"/api/agentes/{agente}").json()
    assert cuenta["cupo_disponible"]["centavos"] == cupo - gastado


def test_el_mes_trae_la_alerta_de_cobro_duplicado(demo) -> None:
    c, _ = demo
    codigos = [a["codigo"] for a in c.get("/api/finanzas").json()["alertas"]]

    assert "COBRO_DUPLICADO" in codigos


def test_reiniciar_deja_la_demo_como_nueva(demo) -> None:
    c, app = demo
    c.post(
        "/api/finanzas/ingresos",
        json={"monto": {"centavos": 5_000, "moneda": "USD"}, "concepto": "Extra"},
    )
    assert c.get("/api/finanzas").json()["ingresos_del_mes"]["centavos"] == 185_000

    r = c.post("/api/demo/reiniciar")

    assert r.status_code == 200
    assert c.get("/api/finanzas").json()["ingresos_del_mes"]["centavos"] == 180_000
