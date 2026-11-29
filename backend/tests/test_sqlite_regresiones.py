"""Regression tests for SQLite persistence."""

from datetime import UTC, datetime, timedelta

import pytest

from evolutronia.adapters.outbound.sqlite.db import crear_sesion_factory
from evolutronia.adapters.outbound.sqlite.repositorios import (
    SQLiteRepositorioAgentes,
    SQLiteRepositorioFinanzas,
    SQLiteRepositorioMovimientos,
    SQLiteRepositorioOperaciones,
)
from evolutronia.domain.models import (
    CuentaAgente,
    Dinero,
    EstadoOperacion,
    Movimiento,
    Operacion,
    PlanReparto,
    ReglaReparto,
    Reglas,
    TipoAporte,
    TipoOperacion,
)


@pytest.fixture
def database(tmp_path):
    return f"sqlite:///{tmp_path / 'test.db'}"


def agent(agent_id="ag-1", frozen=False):
    return CuentaAgente(
        id=agent_id,
        nombre="Test agent",
        cupo_disponible=Dinero(10000, "USD"),
        reglas=Reglas(
            tope_por_compra=Dinero(5000, "USD"),
            categorias_permitidas=frozenset({"electronica"}),
            comercios_vinculados=frozenset({"Amazon"}),
            congelado=frozen,
        ),
    )


def test_sqlite_lista_agentes_tras_reinicio(database):
    repo = SQLiteRepositorioAgentes(crear_sesion_factory(database))

    first = agent("ag-1")
    second = agent("ag-2")

    repo.guardar(first)
    repo.guardar(second)

    reopened = SQLiteRepositorioAgentes(crear_sesion_factory(database))

    assert {a.id for a in reopened.listar()} == {
        "ag-1",
        "ag-2",
    }


def test_sqlite_conserva_agente_congelado(database):
    repo = SQLiteRepositorioAgentes(crear_sesion_factory(database))

    original = agent(frozen=True)
    repo.guardar(original)

    reopened = SQLiteRepositorioAgentes(crear_sesion_factory(database))

    recovered = reopened.obtener(original.id)

    assert recovered is not None
    assert recovered.reglas.congelado is True
    assert recovered == original


def test_sqlite_conserva_vencimiento_utc(database):
    repo = SQLiteRepositorioOperaciones(crear_sesion_factory(database))

    expiration = datetime.now(UTC) + timedelta(minutes=15)

    operation = Operacion(
        id="op-1",
        tipo=TipoOperacion.COMPRA,
        monto=Dinero(1500, "USD"),
        estado=EstadoOperacion.PENDIENTE,
        vence_en=expiration,
        clave_idempotencia="operation-1",
        agente_id="ag-1",
        solicitud_id="request-1",
    )

    repo.guardar(operation)

    reopened = SQLiteRepositorioOperaciones(crear_sesion_factory(database))

    recovered = reopened.obtener(operation.id)

    assert recovered is not None
    assert recovered.vence_en == expiration
    assert recovered.vence_en > datetime.now(UTC)
    assert recovered == operation


def test_sqlite_conserva_fecha_utc_del_movimiento(database):
    repo = SQLiteRepositorioMovimientos(crear_sesion_factory(database))

    movement = Movimiento(
        id="movement-1",
        operacion_id="op-1",
        tipo=TipoOperacion.COMPRA,
        monto=Dinero(1500, "USD"),
        fecha=datetime.now(UTC),
        explicacion="Test purchase",
        agente_id="ag-1",
    )

    repo.agregar(movement)

    reopened = SQLiteRepositorioMovimientos(crear_sesion_factory(database))

    assert reopened.listar() == [movement]


def test_sqlite_conserva_moneda_del_plan(database):
    repo = SQLiteRepositorioFinanzas(crear_sesion_factory(database))

    plan = PlanReparto(
        reglas=(
            ReglaReparto(
                alcancia="emergencia",
                tipo=TipoAporte.PORCENTAJE,
                valor=10,
                moneda="USDT",
            ),
            ReglaReparto(
                alcancia="alquiler",
                tipo=TipoAporte.FIJO,
                valor=50000,
            ),
        ),
    )

    repo.guardar_plan(plan)

    reopened = SQLiteRepositorioFinanzas(crear_sesion_factory(database))

    assert reopened.plan() == plan


def test_sqlite_migra_base_antigua_sin_perder_agentes(database):
    from sqlalchemy import create_engine, inspect

    repo = SQLiteRepositorioAgentes(crear_sesion_factory(database))
    original = agent()
    repo.guardar(original)

    engine = create_engine(database)

    with engine.begin() as connection:
        connection.exec_driver_sql("ALTER TABLE cuentas_agente DROP COLUMN congelado")

        columns = {column["name"] for column in inspect(connection).get_columns("cuentas_agente")}

        assert "congelado" not in columns

    engine.dispose()

    reopened = SQLiteRepositorioAgentes(crear_sesion_factory(database))
    recovered = reopened.obtener(original.id)

    assert recovered is not None
    assert recovered.nombre == original.nombre
    assert recovered.cupo_disponible == original.cupo_disponible
    assert recovered.reglas.congelado is True

    new_agent = agent("ag-new")
    reopened.guardar(new_agent)

    assert reopened.obtener("ag-new") == new_agent

    reopened_again = SQLiteRepositorioAgentes(crear_sesion_factory(database))

    assert len(reopened_again.listar()) == 2
    assert reopened_again.obtener(original.id) == recovered
