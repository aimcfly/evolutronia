"""Versión pública: sin documentación interactiva y CORS solo para los orígenes declarados."""

from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app


def test_en_modo_demo_no_hay_docs(monkeypatch) -> None:
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    c = TestClient(crear_app())

    assert c.get("/docs").status_code == 404
    assert c.get("/openapi.json").status_code == 404


def test_en_desarrollo_si_hay_docs(monkeypatch) -> None:
    monkeypatch.delenv("EVOLUTRONIA_DEMO", raising=False)
    c = TestClient(crear_app())

    assert c.get("/docs").status_code == 200


def test_cors_solo_para_origenes_declarados(monkeypatch) -> None:
    monkeypatch.setenv("EVOLUTRONIA_ORIGENES", "https://demo.ejemplo.com")
    c = TestClient(crear_app())

    ok = c.get("/api/health", headers={"Origin": "https://demo.ejemplo.com"})
    otro = c.get("/api/health", headers={"Origin": "https://malo.com"})

    assert ok.headers.get("access-control-allow-origin") == "https://demo.ejemplo.com"
    assert "access-control-allow-origin" not in otro.headers


def test_ingreso_absurdo_se_rechaza(monkeypatch) -> None:
    monkeypatch.delenv("EVOLUTRONIA_DEMO", raising=False)
    c = TestClient(crear_app())

    r = c.post(
        "/api/finanzas/ingresos",
        json={"monto": {"centavos": 10**18, "moneda": "USD"}, "concepto": "x"},
    )

    assert r.status_code == 422


def test_limite_de_escrituras_por_visitante(monkeypatch) -> None:
    from evolutronia.adapters.inbound.http import demo

    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.setattr(demo, "ESCRITURAS_POR_MINUTO", 3)
    c = TestClient(crear_app())
    cuerpo = {"monto": {"centavos": 100, "moneda": "USD"}, "concepto": "x"}

    codigos = [c.post("/api/finanzas/ingresos", json=cuerpo).status_code for _ in range(4)]

    assert codigos == [201, 201, 201, 429]
    assert c.get("/api/finanzas").status_code == 200  # leer sigue permitido


def test_la_demo_se_limpia_sola_tras_inactividad(monkeypatch) -> None:
    from evolutronia.adapters.inbound.http import demo

    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    app = crear_app()
    c = TestClient(app)
    c.post(
        "/api/finanzas/ingresos",
        json={"monto": {"centavos": 5_000, "moneda": "USD"}, "concepto": "Extra"},
    )
    assert c.get("/api/finanzas").json()["ingresos_del_mes"]["centavos"] == 185_000

    guardia = app.guardia_demo
    guardia.ultimo_uso -= demo.INACTIVIDAD_SEGUNDOS + 1

    assert c.get("/api/finanzas").json()["ingresos_del_mes"]["centavos"] == 180_000
