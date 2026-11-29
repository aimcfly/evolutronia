"""Regression tests for public demo protection."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app
from evolutronia.adapters.inbound.http.demo import (
    ESCRITURAS_POR_MINUTO,
    INACTIVIDAD_SEGUNDOS,
    GuardiaDemo,
)


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.setenv("EVOLUTRONIA_DEMO_TOKEN", "test-secret")
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)

    app = crear_app()
    clock = [0.0]
    app.guardia_demo = GuardiaDemo(reloj=lambda: clock[0])

    return TestClient(app), app, clock


def test_healthchecks_no_impiden_reinicio_por_inactividad(demo):
    c, app, clock = demo
    original = app.state.demo.agente_id

    for elapsed in range(30, INACTIVIDAD_SEGUNDOS + 31, 30):
        clock[0] = float(elapsed)
        assert c.get("/api/health").status_code == 200
        assert app.state.demo.agente_id == original

    assert c.get("/api/agentes").status_code == 200
    assert app.state.demo.agente_id != original


def pause_payment(c, app, monkeypatch):
    started = Event()
    release = Event()
    original_pay = app.state.belo.pagar
    operation = c.get("/api/operaciones").json()[0]

    def paused_pay(*args, **kwargs):
        started.set()
        assert release.wait(timeout=10)
        return original_pay(*args, **kwargs)

    monkeypatch.setattr(app.state.belo, "pagar", paused_pay)

    def approve():
        return c.post(
            f"/api/operaciones/{operation['id']}/aprobar",
            json={"codigo": operation["codigo_demo"]},
        )

    return started, release, approve


def test_reinicio_automatico_no_interrumpe_pago(demo, monkeypatch):
    c, app, clock = demo
    original = app.state.demo.agente_id

    started, release, approve = pause_payment(c, app, monkeypatch)

    with ThreadPoolExecutor(max_workers=2) as executor:
        payment = executor.submit(approve)

        try:
            assert started.wait(timeout=5)
            clock[0] += INACTIVIDAD_SEGUNDOS + 1

            response = c.get("/api/agentes")
            current = app.state.demo.agente_id
        finally:
            release.set()

        result = payment.result(timeout=10)

    assert response.status_code == 200
    assert result.status_code == 200
    assert current == original
    assert app.state.demo.agente_id == original


def test_reinicio_manual_no_interrumpe_pago(demo, monkeypatch):
    c, app, _ = demo
    original = app.state.demo.agente_id

    started, release, approve = pause_payment(c, app, monkeypatch)

    with ThreadPoolExecutor(max_workers=2) as executor:
        payment = executor.submit(approve)

        try:
            assert started.wait(timeout=5)

            response = c.post(
                "/api/demo/reiniciar",
                headers={"X-Demo-Token": "test-secret"},
            )
        finally:
            release.set()

        result = payment.result(timeout=10)

    assert result.status_code == 200
    assert response.status_code == 409
    assert app.state.demo.agente_id == original

    retry = c.post(
        "/api/demo/reiniciar",
        headers={"X-Demo-Token": "test-secret"},
    )

    assert retry.status_code == 200
    assert app.state.demo.agente_id != original


def test_intentos_de_reinicio_tienen_limite(demo):
    c, _, _ = demo

    for _ in range(ESCRITURAS_POR_MINUTO):
        response = c.post(
            "/api/demo/reiniciar",
            headers={"X-Demo-Token": "incorrect"},
        )

        assert response.status_code == 403

    response = c.post(
        "/api/demo/reiniciar",
        headers={"X-Demo-Token": "incorrect"},
    )

    assert response.status_code == 429
