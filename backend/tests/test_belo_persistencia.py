"""Persistence and idempotency tests for simulated Belo."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from evolutronia.adapters.outbound.belo.simulado import SimulatedBeloGateway
from evolutronia.domain.models import (
    Dinero,
    EstadoOperacion,
    Operacion,
    TipoOperacion,
)


@pytest.fixture
def database(tmp_path):
    return f"sqlite:///{tmp_path / 'belo.db'}"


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


def open_gateway(database, initial=100000):
    return SimulatedBeloGateway(
        Dinero(initial, "USD"),
        database_url=database,
    )


def funded_gateway(database):
    gateway = open_gateway(database)
    gateway.mover_a_alcancia(
        "agente:001",
        Dinero(10000, "USD"),
        "transfer-001",
    )
    return gateway


def test_belo_conserva_saldos_tras_reinicio(database):
    gateway = funded_gateway(database)

    gateway.mover_a_alcancia(
        "emergencia",
        Dinero(20000, "USD"),
        "transfer-002",
    )

    reopened = open_gateway(database)

    assert reopened.saldo_principal() == Dinero(70000, "USD")
    assert reopened.saldo_alcancia("agente:001") == Dinero(10000, "USD")
    assert reopened.saldo_alcancia("emergencia") == Dinero(20000, "USD")


def test_belo_no_reinicializa_saldo_existente(database):
    funded_gateway(database)

    reopened = open_gateway(database, initial=999999)

    assert reopened.saldo_principal() == Dinero(90000, "USD")


def test_belo_transferencia_idempotente_tras_reinicio(database):
    funded_gateway(database)

    reopened = open_gateway(database)

    reopened.mover_a_alcancia(
        "agente:001",
        Dinero(10000, "USD"),
        "transfer-001",
    )

    assert reopened.saldo_principal() == Dinero(90000, "USD")
    assert reopened.saldo_alcancia("agente:001") == Dinero(10000, "USD")


def test_belo_pago_idempotente_tras_reinicio(database, operation):
    gateway = funded_gateway(database)
    reference = gateway.pagar(operation)

    reopened = open_gateway(database)

    assert reopened.pagar(operation) == reference
    assert reopened.saldo_alcancia("agente:001") == Dinero(7000, "USD")
    assert reopened.saldo_principal() == Dinero(90000, "USD")


def test_belo_rechaza_operacion_duplicada_tras_reinicio(database, operation):
    gateway = funded_gateway(database)
    gateway.pagar(operation)

    reopened = open_gateway(database)

    duplicate = replace(
        operation,
        clave_idempotencia="payment-002",
    )

    with pytest.raises(ValueError):
        reopened.pagar(duplicate)

    assert reopened.saldo_alcancia("agente:001") == Dinero(7000, "USD")


def test_belo_rechaza_conflicto_de_idempotencia(database):
    funded_gateway(database)

    reopened = open_gateway(database)

    with pytest.raises(ValueError):
        reopened.mover_a_alcancia(
            "agente:001",
            Dinero(5000, "USD"),
            "transfer-001",
        )

    assert reopened.saldo_principal() == Dinero(90000, "USD")
    assert reopened.saldo_alcancia("agente:001") == Dinero(10000, "USD")


def test_belo_pago_fallido_no_modifica_datos(database, operation):
    gateway = funded_gateway(database)

    invalid = replace(
        operation,
        monto=Dinero(20000, "USD"),
    )

    with pytest.raises(ValueError):
        gateway.pagar(invalid)

    reopened = open_gateway(database)

    assert reopened.saldo_principal() == Dinero(90000, "USD")
    assert reopened.saldo_alcancia("agente:001") == Dinero(10000, "USD")

    reopened.pagar(operation)

    assert reopened.saldo_alcancia("agente:001") == Dinero(7000, "USD")


def test_belo_pago_concurrente_entre_instancias(database, operation):
    first = funded_gateway(database)
    second = open_gateway(database)

    with ThreadPoolExecutor(max_workers=2) as executor:
        references = list(
            executor.map(
                lambda gateway: gateway.pagar(operation),
                [first, second],
            )
        )

    assert references[0] == references[1]

    reopened = open_gateway(database)

    assert reopened.saldo_alcancia("agente:001") == Dinero(7000, "USD")
    assert reopened.saldo_principal() == Dinero(90000, "USD")


def test_belo_revierte_escritura_fallida(database, operation, monkeypatch):
    from evolutronia.adapters.outbound.belo.persistencia import (
        SQLiteBeloStore,
    )

    gateway = funded_gateway(database)
    original_save = SQLiteBeloStore.save

    def failing_save(connection, state):
        original_save(connection, state)
        raise RuntimeError("Simulated database failure")

    with monkeypatch.context() as patch:
        patch.setattr(
            SQLiteBeloStore,
            "save",
            staticmethod(failing_save),
        )

        with pytest.raises(
            RuntimeError,
            match="Simulated database failure",
        ):
            gateway.pagar(operation)

    reopened = open_gateway(database)

    assert reopened.saldo_alcancia("agente:001") == Dinero(10000, "USD")

    assert reopened.saldo_principal() == Dinero(90000, "USD")

    reference = gateway.pagar(operation)

    assert reopened.pagar(operation) == reference
    assert reopened.saldo_alcancia("agente:001") == Dinero(7000, "USD")


def test_belo_transferencias_concurrentes_no_exceden_saldo(
    database,
):
    first = open_gateway(database)
    second = open_gateway(database)

    def transfer(data):
        gateway, key = data

        try:
            gateway.mover_a_alcancia(
                "emergencia",
                Dinero(70000, "USD"),
                key,
            )
            return True
        except ValueError as error:
            assert str(error) == "Insufficient funds"
            return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(
            executor.map(
                transfer,
                [
                    (first, "transfer-a"),
                    (second, "transfer-b"),
                ],
            )
        )

    assert sorted(results) == [False, True]

    reopened = open_gateway(database)

    assert reopened.saldo_principal() == Dinero(30000, "USD")

    assert reopened.saldo_alcancia("emergencia") == Dinero(70000, "USD")


def test_belo_rechaza_clave_de_transferencia_en_pago(database, operation):
    funded_gateway(database)
    reopened = open_gateway(database)

    conflicting = replace(
        operation,
        clave_idempotencia="transfer-001",
    )

    with pytest.raises(ValueError, match="Idempotency key conflict"):
        reopened.pagar(conflicting)

    assert reopened.saldo_alcancia("agente:001") == Dinero(10000, "USD")
