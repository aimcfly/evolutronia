"""Tests for durable application state."""

from datetime import UTC, datetime, timedelta

import pytest

from evolutronia.application.aprobaciones import ApprovalChallenge
from evolutronia.application.compras import PurchaseResult
from evolutronia.domain.models import (
    Candidato,
    Decision,
    Dinero,
    EstadoOperacion,
    Operacion,
    Producto,
    Razon,
    Reglas,
    SolicitudCompra,
    TipoOperacion,
    Veredicto,
)


@pytest.fixture
def database(tmp_path):
    return f"sqlite:///{tmp_path / 'estado.db'}"


def test_estado_recupera_datos_tras_reinicio(database):
    from evolutronia.adapters.outbound.sqlite.estado import SQLiteStateStore

    store = SQLiteStateStore(database)

    assert store.load() is None

    revision = store.save(
        b'{"balance":100000}',
        expected_revision=None,
    )

    reopened = SQLiteStateStore(database)

    assert reopened.load() == (
        revision,
        b'{"balance":100000}',
    )


def test_estado_rechaza_escritura_desactualizada(database):
    from evolutronia.adapters.outbound.sqlite.estado import (
        SQLiteStateStore,
        StateConflict,
    )

    first = SQLiteStateStore(database)
    second = SQLiteStateStore(database)

    revision = first.save(
        b'{"balance":100000}',
        expected_revision=None,
    )

    updated = first.save(
        b'{"balance":70000}',
        expected_revision=revision,
    )

    with pytest.raises(StateConflict):
        second.save(
            b'{"balance":90000}',
            expected_revision=revision,
        )

    assert second.load() == (
        updated,
        b'{"balance":70000}',
    )


def test_estado_no_sobrescribe_inicializacion_existente(database):
    from evolutronia.adapters.outbound.sqlite.estado import (
        SQLiteStateStore,
        StateConflict,
    )

    first = SQLiteStateStore(database)

    revision = first.save(
        b'{"balance":50000}',
        expected_revision=None,
    )

    reopened = SQLiteStateStore(database)

    with pytest.raises(StateConflict):
        reopened.save(
            b'{"balance":100000}',
            expected_revision=None,
        )

    assert reopened.load() == (
        revision,
        b'{"balance":50000}',
    )


def test_estado_conserva_compra_y_aprobacion(database):
    from evolutronia.adapters.outbound.sqlite.estado import (
        PurchaseState,
        SQLiteStateStore,
        decode_purchase_state,
        encode_purchase_state,
    )

    request = SolicitudCompra(
        id="request-1",
        agente_id="agent-1",
        descripcion="Cargador USB-C",
        categoria="electronica",
        presupuesto_max=Dinero(5000),
        atributos={"conector": "USB-C"},
        marcas_preferidas=frozenset({"Anker"}),
    )

    product = Producto(
        id="product-1",
        titulo="Cargador 65W",
        marca="Anker",
        categoria="electronica",
        precio=Dinero(3000),
        comercio="Amazon",
        atributos={"conector": "USB-C"},
    )

    candidate = Candidato(
        producto=product,
        coincidencia=100,
        razones=(Razon("COMPATIBLE", "Cumple requisitos", True),),
    )

    decision = Decision(
        veredicto=Veredicto.PEDIR_APROBACION,
        elegido=candidate,
        alternativas=(candidate,),
        razones=candidate.razones,
    )

    operation = Operacion(
        id="operation-1",
        tipo=TipoOperacion.COMPRA,
        monto=product.precio,
        estado=EstadoOperacion.PENDIENTE,
        vence_en=datetime.now(UTC) + timedelta(minutes=15),
        clave_idempotencia="payment-1",
        agente_id=request.agente_id,
        solicitud_id=request.id,
    )

    rules = Reglas(
        tope_por_compra=Dinero(5000),
        categorias_permitidas=frozenset({"electronica"}),
        comercios_vinculados=frozenset({"Amazon"}),
    )

    result = PurchaseResult(
        solicitud=request,
        decision=decision,
        explicacion="Compra pendiente de aprobacion",
        operacion=operation,
    )

    challenge = ApprovalChallenge(
        operation=operation,
        request=request,
        product=product,
        rules=rules,
        warnings=frozenset({"GASTO_INUSUAL"}),
        code="012345",
        attempts=3,
    )

    original = PurchaseState(
        requests={request.id: result},
        challenges={operation.id: challenge},
        receipts={},
    )

    store = SQLiteStateStore(database)

    store.save(
        encode_purchase_state(original),
        expected_revision=None,
    )

    reopened = SQLiteStateStore(database)

    saved = reopened.load()
    assert saved is not None

    restored = decode_purchase_state(saved[1])

    assert restored == original

    recovered = restored.challenges[operation.id]

    assert recovered.attempts == 3
    assert recovered.code == "012345"
    assert recovered.operation.vence_en > datetime.now(UTC)
    assert recovered.rules == rules

    assert restored.requests[request.id].decision == decision
