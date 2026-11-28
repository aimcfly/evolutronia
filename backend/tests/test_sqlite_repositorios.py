from datetime import datetime, timedelta, timezone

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


def test_repositorio_agentes_guardar_y_obtener():
    sf = crear_sesion_factory("sqlite:///:memory:")
    repo = SQLiteRepositorioAgentes(sf)

    agente = CuentaAgente(
        id="ag-1",
        nombre="Compras Hogar",
        cupo_disponible=Dinero(50000, "USD"),
        reglas=Reglas(
            tope_por_compra=Dinero(15000, "USD"),
            categorias_permitidas=frozenset({"electronica"}),
            marcas_vetadas=frozenset({"marca_x"}),
            comercios_vinculados=frozenset({"belo_shop"}),
            umbral_coincidencia=85,
            automatico=False,
        ),
    )
    repo.guardar(agente)

    recuperado = repo.obtener("ag-1")
    assert recuperado is not None
    assert recuperado.id == "ag-1"
    assert recuperado.cupo_disponible == Dinero(50000, "USD")
    assert recuperado.reglas.categorias_permitidas == frozenset({"electronica"})


def test_repositorio_operaciones_pendientes_y_estados():
    sf = crear_sesion_factory("sqlite:///:memory:")
    repo = SQLiteRepositorioOperaciones(sf)
    vence = datetime.now(timezone.utc) + timedelta(hours=1)

    op1 = Operacion(
        id="op-1",
        tipo=TipoOperacion.COMPRA,
        monto=Dinero(10000, "USD"),
        estado=EstadoOperacion.PENDIENTE,
        vence_en=vence,
        clave_idempotencia="idem-1",
        agente_id="ag-1",
        solicitud_id="sol-1",
    )
    op2 = Operacion(
        id="op-2",
        tipo=TipoOperacion.REPARTO,
        monto=Dinero(25000, "USD"),
        estado=EstadoOperacion.EJECUTADA,
        vence_en=vence,
        clave_idempotencia="idem-2",
    )
    repo.guardar(op1)
    repo.guardar(op2)

    pendientes = repo.pendientes()
    assert [o.id for o in pendientes] == ["op-1"]
    assert repo.obtener("op-2").estado == EstadoOperacion.EJECUTADA


def test_repositorio_movimientos_y_finanzas():
    sf = crear_sesion_factory("sqlite:///:memory:")
    mov_repo = SQLiteRepositorioMovimientos(sf)
    fin_repo = SQLiteRepositorioFinanzas(sf)

    mov = Movimiento(
        id="mov-1",
        operacion_id="op-1",
        tipo=TipoOperacion.COMPRA,
        monto=Dinero(10000, "USD"),
        fecha=datetime(2026, 11, 28, 15, 0, tzinfo=timezone.utc),
        explicacion="Compra aprobada por 100.00 USD.",
        agente_id="ag-1",
    )
    mov_repo.agregar(mov)
    mov_repo.agregar(mov)

    assert len(mov_repo.listar()) == 1
    hist = mov_repo.historial_compras("ag-1")
    assert hist.compras_por_marca == {}

    plan = PlanReparto(
        reglas=(
            ReglaReparto(alcancia="impuestos", tipo=TipoAporte.PORCENTAJE, valor=20),
            ReglaReparto(alcancia="agente:ag-1", tipo=TipoAporte.FIJO, valor=30000),
        )
    )
    fin_repo.guardar_plan(plan)
    assert fin_repo.plan() == plan
    assert fin_repo.situacion_del_mes().ingresos_del_mes == Dinero(0, "USD")
