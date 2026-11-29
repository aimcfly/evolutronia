"""Persistence tests for financial service state."""

import pytest

from evolutronia.adapters.outbound.belo.simulado import SimulatedBeloGateway
from evolutronia.adapters.outbound.finanzas_memoria import (
    InMemoryFinanzasRepository,
)
from evolutronia.application.finanzas import FinanzasService
from evolutronia.domain.ingresos import TipoIngreso
from evolutronia.domain.mapa import Actor, Gasto
from evolutronia.domain.models import (
    Dinero,
    PlanReparto,
    Razon,
    ReglaReparto,
    TipoAporte,
)


@pytest.fixture
def database(tmp_path):
    return f"sqlite:///{tmp_path / 'finanzas.db'}"


@pytest.fixture
def financial_service():
    belo = SimulatedBeloGateway(Dinero(1000000))
    repository = InMemoryFinanzasRepository()
    service = FinanzasService(belo, repository)

    plan = PlanReparto(
        reglas=(
            ReglaReparto(
                alcancia="alquiler",
                tipo=TipoAporte.FIJO,
                valor=50000,
            ),
            ReglaReparto(
                alcancia="agente:001",
                tipo=TipoAporte.PORCENTAJE,
                valor=20,
            ),
        ),
    )

    service.reemplazar_plan(plan)

    return service


def test_estado_conserva_plan_e_ingresos(database, financial_service):
    from evolutronia.adapters.outbound.sqlite.estado import (
        FinanceState,
        SQLiteStateStore,
        decode_finance_state,
        encode_finance_state,
    )

    service = financial_service

    service.registrar_ingreso(
        Dinero(200000),
        "Cliente de Colombia",
        TipoIngreso.PAGO_DE_CLIENTE,
    )

    original = FinanceState(
        plan=service.estado().plan,
        month=service._mes,
        distributions=service._repartos,
    )

    store = SQLiteStateStore(database)

    store.save(
        encode_finance_state(original),
        expected_revision=None,
    )

    reopened = SQLiteStateStore(database)
    saved = reopened.load()

    assert saved is not None

    recovered = decode_finance_state(saved[1])

    assert recovered == original
    assert recovered.month.ingresos[0].monto == Dinero(200000)


def test_estado_conserva_reparto_ejecutado(database, financial_service):
    from evolutronia.adapters.outbound.sqlite.estado import (
        FinanceState,
        SQLiteStateStore,
        decode_finance_state,
        encode_finance_state,
    )

    service = financial_service

    proposal, operation = service.registrar_ingreso(
        Dinero(200000),
        "Cliente",
        TipoIngreso.PAGO_DE_CLIENTE,
    )

    executed = service.ejecutar_reparto(operation.id)

    original = FinanceState(
        plan=service.estado().plan,
        month=service._mes,
        distributions=service._repartos,
    )

    store = SQLiteStateStore(database)

    store.save(
        encode_finance_state(original),
        expected_revision=None,
    )

    saved = SQLiteStateStore(database).load()

    assert saved is not None

    recovered = decode_finance_state(saved[1])
    distribution = recovered.distributions[operation.id]

    assert recovered == original
    assert distribution.ejecutado is True
    assert distribution.operacion == executed
    assert distribution.propuesta == proposal


def test_estado_conserva_gastos_cobros_y_alertas(database, financial_service):
    from evolutronia.adapters.outbound.sqlite.estado import (
        FinanceState,
        SQLiteStateStore,
        decode_finance_state,
        encode_finance_state,
    )

    service = financial_service

    for _ in range(2):
        service.registrar_gasto(
            "agente:001",
            "Suscripcion",
            Dinero(1500),
            Actor.AGENTE_CON_APROBACION,
        )

    original = FinanceState(
        plan=service.estado().plan,
        month=service._mes,
        distributions=service._repartos,
    )

    store = SQLiteStateStore(database)

    store.save(
        encode_finance_state(original),
        expected_revision=None,
    )

    saved = SQLiteStateStore(database).load()

    assert saved is not None

    recovered = decode_finance_state(saved[1])

    assert recovered == original
    assert len(recovered.month.gastos) == 2
    assert len(recovered.month.cobros) == 2

    assert any(alert.codigo == "COBRO_DUPLICADO" for alert in recovered.month.alertas)


def test_estado_conserva_idempotencia_de_gastos(
    financial_service,
):
    from evolutronia.adapters.outbound.sqlite.estado import (
        FinanceState,
        decode_finance_state,
        encode_finance_state,
    )

    service = financial_service

    expense = Gasto(
        alcancia="agente:001",
        destino="Compra",
        monto=Dinero(1500),
        actor=Actor.AGENTE_CON_APROBACION,
    )

    alerts = (
        Razon(
            "COBRO_INUSUAL",
            "Revisar cobro",
            False,
        ),
    )

    original = FinanceState(
        plan=service.estado().plan,
        month=service._mes,
        distributions=service._repartos,
        registered_expenses={
            "operation-001": (expense, alerts),
        },
    )

    recovered = decode_finance_state(encode_finance_state(original))

    assert recovered == original

    assert recovered.registered_expenses["operation-001"] == (expense, alerts)
