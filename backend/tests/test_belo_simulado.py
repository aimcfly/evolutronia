
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from evolutronia.adapters.outbound.belo.simulado import (
    SimulatedBeloGateway,
)
from evolutronia.domain.models import (
    Dinero,
    EstadoOperacion,
    Operacion,
    TipoOperacion,
)


@pytest.fixture
def belo():
    gateway = SimulatedBeloGateway(Dinero(100000, "USD"))
    gateway.mover_a_alcancia(
        "agente:001",
        Dinero(10000, "USD"),
        "transfer-001",
    )
    return gateway


@pytest.fixture
def operation():
    return Operacion(
        id="operation-001",
        tipo=TipoOperacion.COMPRA,
        monto=Dinero(3000, "USD"),
        estado=EstadoOperacion.APROBADA,
        vence_en=datetime.now(UTC) + timedelta(minutes=15),
        clave_idempotencia="payment-001",
        agente_id="001",
        solicitud_id="request-001",
    )


def test_main_balance(belo):
    assert belo.saldo_principal() == Dinero(90000, "USD")


def test_vault_balance(belo):
    assert belo.saldo_alcancia("agente:001") == Dinero(10000, "USD")


def test_negative_initial_balance():
    with pytest.raises(ValueError):
        SimulatedBeloGateway(Dinero(-100, "USD"))


def test_insufficient_funds(belo):
    with pytest.raises(ValueError):
        belo.mover_a_alcancia(
            "agente:001",
            Dinero(200000, "USD"),
            "transfer-002",
        )


@pytest.mark.parametrize("amount", [0, -100])
def test_invalid_amount(belo, amount):
    with pytest.raises(ValueError):
        belo.mover_a_alcancia(
            "agente:001",
            Dinero(amount, "USD"),
            "transfer-002",
        )


def test_currency_mismatch(belo):
    with pytest.raises(ValueError):
        belo.mover_a_alcancia(
            "agente:001",
            Dinero(100, "COP"),
            "transfer-002",
        )


def test_transfer_idempotency(belo):
    belo.mover_a_alcancia(
        "agente:001",
        Dinero(10000, "USD"),
        "transfer-001",
    )

    assert belo.saldo_principal() == Dinero(90000, "USD")
    assert belo.saldo_alcancia("agente:001") == Dinero(10000, "USD")


def test_approved_payment(belo, operation):
    reference = belo.pagar(operation)

    assert reference.startswith("sim-")
    assert belo.saldo_alcancia("agente:001") == Dinero(7000, "USD")
    assert belo.saldo_principal() == Dinero(90000, "USD")


def test_payment_idempotency(belo, operation):
    first = belo.pagar(operation)
    second = belo.pagar(operation)

    assert first == second
    assert belo.saldo_alcancia("agente:001") == Dinero(7000, "USD")


def test_unapproved_payment(belo, operation):
    pending = replace(operation, estado=EstadoOperacion.PENDIENTE)

    with pytest.raises(PermissionError):
        belo.pagar(pending)


def test_expired_payment(belo, operation):
    expired = replace(
        operation,
        vence_en=datetime.now(UTC) - timedelta(minutes=1),
    )

    with pytest.raises(PermissionError):
        belo.pagar(expired)


def test_insufficient_payment_balance(belo, operation):
    expensive = replace(operation, monto=Dinero(20000, "USD"))

    with pytest.raises(ValueError):
        belo.pagar(expensive)


def test_duplicate_operation_with_new_key(belo, operation):
    belo.pagar(operation)

    duplicate = replace(
        operation,
        clave_idempotencia="payment-002",
    )

    with pytest.raises(ValueError):
        belo.pagar(duplicate)


def test_idempotency_conflict(belo, operation):
    belo.pagar(operation)

    modified = replace(operation, monto=Dinero(1000, "USD"))

    with pytest.raises(ValueError):
        belo.pagar(modified)

