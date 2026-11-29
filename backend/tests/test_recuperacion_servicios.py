"""Recovery tests for the complete application service state."""

import pytest

from evolutronia.adapters.inbound.http.app import crear_app
from evolutronia.adapters.outbound.belo.simulado import SimulatedBeloGateway
from evolutronia.application.aprobaciones import ApprovalError
from evolutronia.application.demo import (
    SALDO_INICIAL,
    reglas_demo,
    sembrar_compra_pendiente,
    sembrar_mes,
)
from evolutronia.domain.models import Dinero, EstadoOperacion


@pytest.fixture
def original_app(monkeypatch):
    monkeypatch.delenv("EVOLUTRONIA_DEMO", raising=False)
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)

    wallet = SimulatedBeloGateway(Dinero(SALDO_INICIAL))
    app = crear_app(belo=wallet)

    app.state.demo = sembrar_mes(
        wallet,
        app.state.agent_service,
        app.state.finanzas,
    )

    sembrar_compra_pendiente(
        app.state.purchase_service,
        app.state.demo.agente_id,
    )

    return app


def pending_operation(app):
    operations = app.state.approval_service.operations(EstadoOperacion.PENDIENTE)

    assert len(operations) == 1
    operation = operations[0]

    challenge = app.state.purchase_service._aprobaciones._challenges[operation.id]

    return operation, challenge.code


def recover(app, tmp_path):
    from evolutronia.adapters.outbound.sqlite.estado import (
        SQLiteStateStore,
    )
    from evolutronia.adapters.outbound.sqlite.estado_servicios import (
        capture_services,
        decode_service_state,
        encode_service_state,
        restore_services,
    )

    database = f"sqlite:///{tmp_path / 'services.db'}"

    snapshot = capture_services(app.state)

    store = SQLiteStateStore(database)

    store.save(
        encode_service_state(snapshot),
        expected_revision=None,
    )

    store.close()

    reopened = SQLiteStateStore(database)
    saved = reopened.load()

    assert saved is not None

    # Wallet recovery is isolated from service recovery here.
    new_app = crear_app(belo=app.state.belo)

    restore_services(
        new_app.state,
        decode_service_state(saved[1]),
    )

    reopened.close()

    return new_app


def test_recupera_compra_pendiente(original_app, tmp_path):
    operation, code = pending_operation(original_app)

    before = original_app.state.agent_service.get(operation.agente_id).cupo_disponible

    restored = recover(original_app, tmp_path)

    result = restored.state.purchase_service.get(operation.solicitud_id)

    assert result.operacion == operation

    movement = restored.state.approval_service.approve(
        operation.id,
        code,
    )

    assert movement.operacion_id == operation.id

    after = restored.state.agent_service.get(operation.agente_id).cupo_disponible

    assert after == before - operation.monto


def test_recupera_pago_sin_duplicarlo(original_app, tmp_path):
    operation, code = pending_operation(original_app)

    movement = original_app.state.approval_service.approve(
        operation.id,
        code,
    )

    balance = original_app.state.agent_service.get(operation.agente_id).cupo_disponible

    finances = original_app.state.finanzas.situacion_del_mes()
    financial_map = original_app.state.finanzas.mapa()

    restored = recover(original_app, tmp_path)

    repeated = restored.state.approval_service.approve(
        operation.id,
        code,
    )

    assert repeated == movement

    assert restored.state.agent_service.get(operation.agente_id).cupo_disponible == balance

    assert restored.state.finanzas.situacion_del_mes() == finances
    assert restored.state.finanzas.mapa() == financial_map

    history = restored.state.approval_service.history()

    assert sum(item.operacion_id == operation.id for item in history) == 1

    result = restored.state.purchase_service.get(operation.solicitud_id)

    assert result.operacion.estado == EstadoOperacion.EJECUTADA
    assert result.movimiento == movement


def test_recupera_intentos_de_aprobacion(original_app, tmp_path):
    operation, code = pending_operation(original_app)

    wrong_code = "000000" if code != "000000" else "111111"

    for _ in range(5):
        with pytest.raises(ApprovalError) as error:
            original_app.state.approval_service.approve(
                operation.id,
                wrong_code,
            )

        assert error.value.code == "CODIGO_INVALIDO"

    restored = recover(original_app, tmp_path)

    with pytest.raises(ApprovalError) as error:
        restored.state.approval_service.approve(
            operation.id,
            code,
        )

    assert error.value.code == "INTENTOS_AGOTADOS"


def test_recupera_idempotencia_de_agentes(original_app, tmp_path):
    rules = reglas_demo()

    created = original_app.state.agent_service.create(
        "Segundo agente",
        Dinero(1000),
        rules,
        key="create-agent-retry",
    )

    balance = original_app.state.agent_service.balance()

    restored = recover(original_app, tmp_path)

    repeated = restored.state.agent_service.create(
        "Segundo agente",
        Dinero(1000),
        rules,
        key="create-agent-retry",
    )

    assert repeated == created
    assert restored.state.agent_service.balance() == balance
    assert len(restored.state.agent_service.list()) == 2
