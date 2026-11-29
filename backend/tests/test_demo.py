"""Modo demostración: el mes de ejemplo cuadra en todas las vistas y se puede reiniciar."""

import pytest
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.setenv("EVOLUTRONIA_DEMO_TOKEN", "clave-de-prueba")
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

    r = c.post("/api/demo/reiniciar", headers={"X-Demo-Token": "clave-de-prueba"})

    assert r.status_code == 200
    assert c.get("/api/finanzas").json()["ingresos_del_mes"]["centavos"] == 180_000


def test_reiniciar_sin_la_clave_correcta_se_rechaza(demo) -> None:
    c, _ = demo

    assert c.post("/api/demo/reiniciar").status_code == 403
    assert c.post("/api/demo/reiniciar", headers={"X-Demo-Token": "otra"}).status_code == 403


def test_sin_clave_configurada_el_reinicio_no_existe(monkeypatch) -> None:
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.delenv("EVOLUTRONIA_DEMO_TOKEN", raising=False)
    c = TestClient(crear_app())

    assert c.post("/api/demo/reiniciar", headers={"X-Demo-Token": ""}).status_code == 404


def test_resumen_del_mes_de_ejemplo(demo) -> None:
    c, _ = demo
    frases = c.get("/api/finanzas/resumen").json()["frases"]

    assert frases[0] == "Este mes entraron US$ 1.800,00 desde 4 fuentes."
    assert "5 compras" in frases[2]  # la suscripción duplicada cuenta una vez, con su alerta
    assert frases[3].startswith("Te avisó de")
