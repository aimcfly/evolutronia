"""End-to-end persistence tests for the HTTP application."""

import pytest
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.setenv(
        "EVOLUTRONIA_DEMO_TOKEN",
        "local-test-token",
    )
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)

    return f"sqlite:///{tmp_path / 'application.db'}"


def open_app(database):
    app = crear_app(database_url=database)
    return TestClient(app), app


def get_json(client, url):
    response = client.get(url)
    assert response.status_code == 200, response.text
    return response.json()


def pending_purchase(client):
    operations = get_json(client, "/api/operaciones")

    return next(
        operation
        for operation in operations
        if operation["tipo"] == "COMPRA" and operation["estado"] == "PENDIENTE"
    )


def approve(client, operation):
    return client.post(
        f"/api/operaciones/{operation['id']}/aprobar",
        json={"codigo": operation["codigo_demo"]},
    )


def financial_snapshot(client):
    snapshot = {
        url: get_json(client, url)
        for url in (
            "/api/cuenta",
            "/api/agentes",
            "/api/finanzas",
            "/api/finanzas/mapa",
            "/api/movimientos",
        )
    }

    # Rules use frozensets: their JSON array order is not significant.
    for agent in snapshot["/api/agentes"]:
        for field in (
            "categorias_permitidas",
            "marcas_vetadas",
            "comercios_vinculados",
        ):
            agent["reglas"][field] = sorted(agent["reglas"][field])

    return snapshot


def test_reinicio_conserva_estado_completo(database):
    client, app = open_app(database)

    agent_id = app.state.demo.agente_id

    response = client.post(f"/api/agentes/{agent_id}/congelar")

    assert response.status_code == 200

    original = financial_snapshot(client)

    reopened, new_app = open_app(database)

    assert new_app.state.belo is not app.state.belo
    assert new_app.state.demo.agente_id == agent_id

    assert financial_snapshot(reopened) == original

    agent = get_json(
        reopened,
        f"/api/agentes/{agent_id}",
    )

    assert agent["reglas"]["congelado"] is True


def test_reinicio_no_duplica_pago(database):
    client, _ = open_app(database)
    operation = pending_purchase(client)

    original = approve(client, operation)

    assert original.status_code == 200, original.text

    snapshot = financial_snapshot(client)

    reopened, _ = open_app(database)

    assert financial_snapshot(reopened) == snapshot

    repeated = approve(reopened, operation)

    assert repeated.status_code == 200, repeated.text
    assert repeated.json() == original.json()

    assert financial_snapshot(reopened) == snapshot


def test_reinicio_conserva_intentos_incorrectos(database):
    client, _ = open_app(database)
    operation = pending_purchase(client)

    code = operation["codigo_demo"]
    wrong = "000000" if code != "000000" else "111111"

    url = f"/api/operaciones/{operation['id']}/aprobar"

    for _ in range(3):
        response = client.post(url, json={"codigo": wrong})
        assert response.status_code == 403

    reopened, _ = open_app(database)

    for _ in range(2):
        response = reopened.post(url, json={"codigo": wrong})
        assert response.status_code == 403

    reopened_again, _ = open_app(database)

    denied = approve(reopened_again, operation)

    assert denied.status_code == 403
    assert denied.json()["error"]["codigo"] == ("INTENTOS_AGOTADOS")


def test_reinicio_no_duplica_reparto(database):
    client, _ = open_app(database)

    response = client.put(
        "/api/finanzas/plan",
        json={
            "reglas": [
                {
                    "alcancia": "reserva-prueba",
                    "tipo": "PORCENTAJE",
                    "valor": 25,
                },
            ],
        },
    )

    assert response.status_code == 200

    income = client.post(
        "/api/finanzas/ingresos",
        json={
            "monto": {
                "centavos": 10000,
                "moneda": "USD",
            },
            "concepto": "Test income",
            "tipo": "pago_de_cliente",
        },
    )

    assert income.status_code == 201, income.text

    operation_id = income.json()["operacion"]["id"]

    reopened, _ = open_app(database)

    operation = next(
        item for item in get_json(reopened, "/api/operaciones") if item["id"] == operation_id
    )

    assert operation["codigo_demo"]

    result = approve(reopened, operation)

    assert result.status_code == 200, result.text

    snapshot = financial_snapshot(reopened)

    reopened_again, _ = open_app(database)

    repeated = approve(reopened_again, operation)

    assert repeated.status_code == 200, repeated.text
    assert repeated.json() == result.json()

    assert financial_snapshot(reopened_again) == snapshot

    balances = {
        item["nombre"]: item["saldo"]["centavos"] for item in snapshot["/api/finanzas"]["alcancias"]
    }

    assert balances["reserva-prueba"] == 2500


def test_reinicio_manual_persiste_nueva_demo(database):
    client, app = open_app(database)

    old_agent = app.state.demo.agente_id
    original = financial_snapshot(client)

    forbidden = client.post(
        "/api/demo/reiniciar",
        headers={"X-Demo-Token": "incorrect"},
    )

    assert forbidden.status_code == 403
    assert financial_snapshot(client) == original

    reset = client.post(
        "/api/demo/reiniciar",
        headers={"X-Demo-Token": "local-test-token"},
    )

    assert reset.status_code == 200, reset.text

    new_agent = reset.json()["agente_id"]

    assert new_agent != old_agent

    snapshot = financial_snapshot(client)

    reopened, new_app = open_app(database)

    assert new_app.state.demo.agente_id == new_agent
    assert financial_snapshot(reopened) == snapshot

    assert reopened.get(f"/api/agentes/{old_agent}").status_code == 404


def test_fallo_de_guardado_no_confirma_pago(database, monkeypatch):
    from evolutronia.adapters.outbound.sqlite.estado import (
        SQLiteStateStore,
    )

    client, _ = open_app(database)
    operation = pending_purchase(client)

    original = financial_snapshot(client)

    def fail_save(*args, **kwargs):
        raise RuntimeError("Simulated database failure")

    with monkeypatch.context() as patch:
        patch.setattr(SQLiteStateStore, "save", fail_save)

        response = approve(client, operation)

        assert response.status_code == 503

    assert financial_snapshot(client) == original

    reopened, _ = open_app(database)

    assert financial_snapshot(reopened) == original

    retried = approve(reopened, operation)

    assert retried.status_code == 200, retried.text

    movements = get_json(reopened, "/api/movimientos")

    assert sum(movement["operacion_id"] == operation["id"] for movement in movements) == 1


def test_persistencia_pago_concurrente(database):
    from concurrent.futures import ThreadPoolExecutor

    app = crear_app(database_url=database)

    with TestClient(app) as client:
        operation = pending_purchase(client)

        before = get_json(
            client,
            f"/api/agentes/{operation['agente_id']}",
        )["cupo_disponible"]["centavos"]

        with ThreadPoolExecutor(max_workers=4) as executor:
            responses = list(
                executor.map(
                    lambda _: approve(client, operation),
                    range(4),
                )
            )

        assert all(response.status_code == 200 for response in responses)

        assert all(response.json() == responses[0].json() for response in responses)

        after = get_json(
            client,
            f"/api/agentes/{operation['agente_id']}",
        )["cupo_disponible"]["centavos"]

        assert after == before - operation["monto"]["centavos"]

        snapshot = financial_snapshot(client)

    reopened, _ = open_app(database)

    assert financial_snapshot(reopened) == snapshot

    movements = get_json(reopened, "/api/movimientos")

    assert sum(movement["operacion_id"] == operation["id"] for movement in movements) == 1


def test_persistencia_rechaza_instancia_desactualizada(
    database,
):
    first, _ = open_app(database)
    second, _ = open_app(database)

    operation = pending_purchase(first)

    paid = approve(first, operation)
    assert paid.status_code == 200

    stale = approve(second, operation)
    assert stale.status_code == 503

    reopened, _ = open_app(database)

    repeated = approve(reopened, operation)

    assert repeated.status_code == 200
    assert repeated.json() == paid.json()

    assert financial_snapshot(reopened) == financial_snapshot(first)


def test_persistencia_reinicio_automatico(database):
    from evolutronia.adapters.inbound.http.demo import (
        INACTIVIDAD_SEGUNDOS,
    )

    client, app = open_app(database)

    previous_agent = app.state.demo.agente_id

    app.guardia_demo.ultimo_uso -= INACTIVIDAD_SEGUNDOS + 1

    health = client.get("/api/health")
    assert health.status_code == 200
    assert app.state.demo.agente_id == previous_agent

    agents = get_json(client, "/api/agentes")

    new_agent = app.state.demo.agente_id

    assert new_agent != previous_agent
    assert len(agents) == 1
    assert agents[0]["id"] == new_agent

    snapshot = financial_snapshot(client)

    reopened, new_app = open_app(database)

    assert new_app.state.demo.agente_id == new_agent
    assert financial_snapshot(reopened) == snapshot


def test_persistencia_revierte_pago_ante_fallo_financiero(database, monkeypatch):
    app = crear_app(database_url=database)

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as client:
        operation = pending_purchase(client)

        original = financial_snapshot(client)

        def fail_expense(*args, **kwargs):
            raise RuntimeError("Simulated accounting failure")

        with monkeypatch.context() as patch:
            patch.setattr(
                app.state.finanzas,
                "registrar_gasto",
                fail_expense,
            )

            response = approve(client, operation)
            assert response.status_code == 500

        assert financial_snapshot(client) == original

    reopened, _ = open_app(database)

    assert financial_snapshot(reopened) == original

    retried = approve(reopened, operation)

    assert retried.status_code == 200


def test_persistencia_revierte_escritura_sqlite(database, monkeypatch):
    from sqlalchemy import event

    from evolutronia.adapters.outbound.sqlite.estado import (
        SQLiteStateStore,
    )

    client, _ = open_app(database)
    operation = pending_purchase(client)

    original = financial_snapshot(client)

    original_save = SQLiteStateStore.save

    executed = []

    def fail_after_update(
        connection,
        cursor,
        statement,
        parameters,
        context,
        executemany,
    ):
        if "UPDATE estado_aplicacion" in statement:
            executed.append(True)
            raise RuntimeError("Simulated SQL write failure")

    def failing_save(self, *args, **kwargs):
        event.listen(
            self._engine,
            "after_cursor_execute",
            fail_after_update,
        )

        try:
            return original_save(self, *args, **kwargs)
        finally:
            event.remove(
                self._engine,
                "after_cursor_execute",
                fail_after_update,
            )

    with monkeypatch.context() as patch:
        patch.setattr(
            SQLiteStateStore,
            "save",
            failing_save,
        )

        response = approve(client, operation)

        assert response.status_code == 503

    assert executed == [True]

    assert financial_snapshot(client) == original

    reopened, _ = open_app(database)

    assert financial_snapshot(reopened) == original

    retried = approve(reopened, operation)

    assert retried.status_code == 200
