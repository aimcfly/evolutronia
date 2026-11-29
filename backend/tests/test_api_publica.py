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
