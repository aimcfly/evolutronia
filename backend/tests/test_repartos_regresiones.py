"""Regression tests for financial distributions."""

import pytest
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app
from evolutronia.adapters.outbound.belo.simulado import SimulatedBeloGateway
from evolutronia.application.finanzas import FinanzasError
from evolutronia.domain.models import Dinero


def usd(amount):
    return {"centavos": amount, "moneda": "USD"}


def create_income(c, amount=10000):
    response = c.post(
        "/api/finanzas/ingresos",
        json={
            "monto": usd(amount),
            "concepto": "Test income",
            "tipo": "pago_de_cliente",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["operacion"]["id"]


def set_plan(c, rules):
    response = c.put(
        "/api/finanzas/plan",
        json={"reglas": rules},
    )
    assert response.status_code == 200, response.text


def balances(c):
    finance = c.get("/api/finanzas").json()
    return {item["nombre"]: item["saldo"]["centavos"] for item in finance["alcancias"]}


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)

    app = crear_app()
    c = TestClient(app)

    set_plan(
        c,
        [
            {"alcancia": "reserva-prueba", "tipo": "PORCENTAJE", "valor": 25},
        ],
    )

    return c, app


@pytest.fixture
def finance(monkeypatch):
    monkeypatch.delenv("EVOLUTRONIA_DEMO", raising=False)
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)

    app = crear_app(
        belo=SimulatedBeloGateway(Dinero(200000, "USD")),
    )

    return TestClient(app), app


def test_reparto_aparece_y_se_aprueba_una_sola_vez(demo):
    c, _ = demo
    operation_id = create_income(c)

    operations = c.get(
        "/api/operaciones",
        params={"estado": "PENDIENTE"},
    ).json()

    operation = next(
        (o for o in operations if o["id"] == operation_id),
        None,
    )

    assert operation is not None
    assert operation["tipo"] == "REPARTO"
    assert operation["codigo_demo"]
    assert balances(c)["reserva-prueba"] == 0

    url = f"/api/operaciones/{operation_id}/aprobar"
    body = {"codigo": operation["codigo_demo"]}

    first = c.post(url, json=body)
    second = c.post(url, json=body)

    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert first.json() == second.json()
    assert first.json()["tipo"] == "REPARTO"
    assert balances(c)["reserva-prueba"] == 2500

    movements = c.get("/api/movimientos").json()

    assert sum(m["operacion_id"] == operation_id for m in movements) == 1

    operations = c.get(
        "/api/operaciones",
        params={"estado": "EJECUTADA"},
    ).json()

    assert any(o["id"] == operation_id for o in operations)


def test_reparto_requiere_codigo_y_admite_rechazo(demo):
    c, _ = demo
    operation_id = create_income(c)

    wrong_code = c.post(
        f"/api/operaciones/{operation_id}/aprobar",
        json={"codigo": "incorrect"},
    )

    assert wrong_code.status_code == 403
    assert balances(c)["reserva-prueba"] == 0

    operation = next(o for o in c.get("/api/operaciones").json() if o["id"] == operation_id)

    rejection = c.post(
        f"/api/operaciones/{operation_id}/rechazar",
    )

    assert rejection.status_code == 200
    assert rejection.json()["estado"] == "RECHAZADA"

    approval = c.post(
        f"/api/operaciones/{operation_id}/aprobar",
        json={"codigo": operation["codigo_demo"]},
    )

    assert approval.status_code == 409
    assert balances(c)["reserva-prueba"] == 0


def test_reparto_no_duplica_contabilidad_tras_fallo(finance, monkeypatch):
    c, app = finance

    set_plan(
        c,
        [
            {"alcancia": "alquiler", "tipo": "PORCENTAJE", "valor": 25},
            {"alcancia": "impuestos", "tipo": "PORCENTAJE", "valor": 25},
        ],
    )

    operation_id = create_income(c)
    service = app.state.finanzas

    original_transfer = app.state.belo.mover_a_alcancia

    def partial_failure(alcancia, monto, clave_idempotencia):
        if alcancia == "impuestos":
            raise RuntimeError("Simulated transfer failure")

        return original_transfer(alcancia, monto, clave_idempotencia)

    monkeypatch.setattr(
        app.state.belo,
        "mover_a_alcancia",
        partial_failure,
    )

    with pytest.raises(RuntimeError):
        service.ejecutar_reparto(operation_id)

    monkeypatch.setattr(
        app.state.belo,
        "mover_a_alcancia",
        original_transfer,
    )

    service.ejecutar_reparto(operation_id)

    assert balances(c) == {
        "alquiler": 2500,
        "impuestos": 2500,
    }

    state = c.get("/api/finanzas").json()

    assert state["obligaciones_reservadas"] == usd(5000)

    service.ejecutar_reparto(operation_id)

    assert c.get("/api/finanzas").json() == state


def test_reparto_sin_saldo_no_mueve_fondos_parcialmente(finance):
    c, app = finance

    set_plan(
        c,
        [
            {"alcancia": "alquiler", "tipo": "FIJO", "valor": 150000},
            {"alcancia": "impuestos", "tipo": "FIJO", "valor": 100000},
        ],
    )

    operation_id = create_income(c, 250000)

    initial_balance = c.get("/api/finanzas").json()["libre"]

    with pytest.raises((FinanzasError, ValueError)) as error:
        app.state.finanzas.ejecutar_reparto(operation_id)

    assert balances(c) == {
        "alquiler": 0,
        "impuestos": 0,
    }

    assert c.get("/api/finanzas").json()["libre"] == initial_balance
    assert isinstance(error.value, FinanzasError)
    assert error.value.status == 409


def test_repartos_pendientes_no_exceden_meta_fija(finance):
    c, app = finance

    set_plan(
        c,
        [
            {"alcancia": "alquiler", "tipo": "FIJO", "valor": 50000},
        ],
    )

    first = create_income(c, 60000)
    second = create_income(c, 60000)

    service = app.state.finanzas

    service.ejecutar_reparto(first)

    assert balances(c)["alquiler"] == 50000

    with pytest.raises(FinanzasError) as error:
        service.ejecutar_reparto(second)

    assert error.value.status == 409
    assert balances(c)["alquiler"] == 50000


def get_operation(c, operation_id):
    return next(o for o in c.get("/api/operaciones").json() if o["id"] == operation_id)


def test_reparto_limita_intentos_de_aprobacion(demo):
    c, _ = demo
    operation_id = create_income(c)
    code = get_operation(c, operation_id)["codigo_demo"]

    url = f"/api/operaciones/{operation_id}/aprobar"

    assert len(code) == 6
    assert code.isdigit()

    for _ in range(5):
        response = c.post(url, json={"codigo": "incorrect"})
        assert response.status_code == 403

    response = c.post(url, json={"codigo": code})

    assert response.status_code == 403
    assert response.json()["error"]["codigo"] == "INTENTOS_AGOTADOS"
    assert get_operation(c, operation_id)["codigo_demo"] is None
    assert balances(c)["reserva-prueba"] == 0


def test_reparto_vencido_no_admite_aprobacion(demo):
    from dataclasses import replace
    from datetime import UTC, datetime, timedelta

    c, app = demo
    operation_id = create_income(c)
    code = get_operation(c, operation_id)["codigo_demo"]

    reparto = app.state.finanzas._repartos[operation_id]

    reparto.operacion = replace(
        reparto.operacion,
        vence_en=datetime.now(UTC) - timedelta(seconds=1),
    )

    response = c.post(
        f"/api/operaciones/{operation_id}/aprobar",
        json={"codigo": code},
    )

    assert response.status_code == 410
    assert get_operation(c, operation_id)["estado"] == "VENCIDA"
    assert get_operation(c, operation_id)["codigo_demo"] is None
    assert balances(c)["reserva-prueba"] == 0


def test_reparto_no_expone_codigo_fuera_de_demo(finance):
    c, _ = finance

    set_plan(
        c,
        [
            {"alcancia": "alquiler", "tipo": "PORCENTAJE", "valor": 25},
        ],
    )

    operation_id = create_income(c)

    assert get_operation(c, operation_id)["codigo_demo"] is None
    assert balances(c)["alquiler"] == 0


def test_reparto_ejecutado_no_admite_codigo_incorrecto(demo):
    c, _ = demo
    operation_id = create_income(c)
    code = get_operation(c, operation_id)["codigo_demo"]

    url = f"/api/operaciones/{operation_id}/aprobar"

    assert c.post(url, json={"codigo": code}).status_code == 200
    assert c.post(url, json={"codigo": "incorrect"}).status_code == 403

    assert balances(c)["reserva-prueba"] == 2500

    movements = c.get("/api/movimientos").json()

    assert sum(m["operacion_id"] == operation_id for m in movements) == 1


def test_reparto_recupera_transferencia_ya_realizada(finance, monkeypatch):
    c, app = finance

    set_plan(
        c,
        [
            {"alcancia": "alquiler", "tipo": "PORCENTAJE", "valor": 25},
        ],
    )

    operation_id = create_income(c)
    original_transfer = app.state.belo.mover_a_alcancia

    def failure_after_transfer(*args, **kwargs):
        original_transfer(*args, **kwargs)
        raise RuntimeError("Simulated failure after transfer")

    monkeypatch.setattr(
        app.state.belo,
        "mover_a_alcancia",
        failure_after_transfer,
    )

    with pytest.raises(RuntimeError):
        app.state.finanzas.ejecutar_reparto(operation_id)

    assert balances(c)["alquiler"] == 2500

    monkeypatch.setattr(
        app.state.belo,
        "mover_a_alcancia",
        original_transfer,
    )

    app.state.finanzas.ejecutar_reparto(operation_id)

    assert balances(c)["alquiler"] == 2500

    state = c.get("/api/finanzas").json()

    assert state["obligaciones_reservadas"] == usd(2500)
