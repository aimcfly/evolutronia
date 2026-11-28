from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.aprobaciones import router
from evolutronia.adapters.outbound.agentes_memoria import (
    InMemoryAgentRepository,
)
from evolutronia.adapters.outbound.belo.simulado import (
    SimulatedBeloGateway,
)
from evolutronia.application.aprobaciones import ApprovalService
from evolutronia.domain.decidir import decidir
from evolutronia.domain.models import (
    CuentaAgente,
    Dinero,
    EstadoOperacion,
    HistorialCompras,
    Operacion,
    Producto,
    Reglas,
    SituacionFinanciera,
    SolicitudCompra,
    TipoOperacion,
)


class MemoryOperations:
    def __init__(self):
        self.data = {}

    def obtener(self, operation_id):
        return self.data.get(operation_id)

    def guardar(self, operation):
        self.data[operation.id] = operation


class MemoryMovements:
    def __init__(self):
        self.data = []

    def agregar(self, movement):
        self.data.append(movement)

    def listar(self):
        return list(self.data)

    def historial_compras(self, agent_id):
        return HistorialCompras()


class DemoCatalog:
    def __init__(self):
        self.product = Producto(
            id="esp32",
            titulo="ESP32 DevKit",
            marca="Espressif",
            categoria="electronica",
            precio=Dinero(1200),
            comercio="DemoStore",
            atributos={"wifi": "si"},
        )

    def buscar(self, request):
        return [self.product]


class DemoFinances:
    def situacion_del_mes(self):
        return SituacionFinanciera(
            ingresos_del_mes=Dinero(100000),
            obligaciones_reservadas=Dinero(30000),
            gastado_en_el_mes=Dinero(10000),
        )


@pytest.fixture
def client():
    belo = SimulatedBeloGateway(Dinero(100000))

    belo.mover_a_alcancia(
        "agente:001",
        Dinero(10000),
        "fund-001",
    )

    agents = InMemoryAgentRepository()
    catalog = DemoCatalog()
    operations = MemoryOperations()
    movements = MemoryMovements()
    finances = DemoFinances()

    agent = CuentaAgente(
        id="001",
        nombre="Electrónica",
        cupo_disponible=Dinero(10000),
        reglas=Reglas(tope_por_compra=Dinero(5000)),
    )

    agents.guardar(agent)

    request = SolicitudCompra(
        id="request-001",
        agente_id=agent.id,
        descripcion="Microcontrolador ESP32",
        categoria="electronica",
        presupuesto_max=Dinero(5000),
        atributos={"wifi": "si"},
    )

    decision = decidir(
        request,
        catalog.buscar(request),
        agent,
        HistorialCompras(),
        finances.situacion_del_mes(),
    )

    operation = Operacion(
        id="operation-001",
        tipo=TipoOperacion.COMPRA,
        monto=Dinero(1200),
        estado=EstadoOperacion.PENDIENTE,
        vence_en=datetime.now(UTC) + timedelta(minutes=15),
        clave_idempotencia="payment-001",
        agente_id=agent.id,
        solicitud_id=request.id,
    )

    operations.guardar(operation)

    approvals = ApprovalService(
        belo,
        agents,
        catalog,
        operations,
        movements,
        finances,
        demo_mode=True,
    )

    approvals.register(
        operation,
        request,
        decision,
        agent.reglas,
    )

    app = FastAPI()
    app.state.approval_service = approvals
    app.state.belo = belo
    app.state.agents = agents
    app.state.catalog = catalog
    app.state.operations = operations
    app.include_router(router)

    with TestClient(app) as test_client:
        yield test_client


def approval_code(client):
    response = client.get(
        "/api/operaciones",
        params={"estado": "PENDIENTE"},
    )

    return response.json()[0]["codigo_demo"]


def approve(client, code):
    return client.post(
        "/api/operaciones/operation-001/aprobar",
        json={"codigo": code},
    )


def wrong_code(code):
    return f"{(int(code) + 1) % 1000000:06d}"


def test_pending_operation(client):
    code = approval_code(client)

    assert len(code) == 6
    assert code.isdigit()


def test_successful_approval(client):
    response = approve(client, approval_code(client))

    assert response.status_code == 200
    assert response.json()["monto"]["centavos"] == 1200

    balance = client.app.state.belo.saldo_alcancia("agente:001")

    assert balance.centavos == 8800


def test_invalid_code(client):
    code = wrong_code(approval_code(client))

    assert approve(client, code).status_code == 403
    assert client.app.state.belo.saldo_alcancia("agente:001") == Dinero(10000)


def test_attempt_limit(client):
    code = approval_code(client)

    for _ in range(5):
        assert approve(client, wrong_code(code)).status_code == 403

    response = approve(client, code)

    assert response.status_code == 403
    assert response.json()["error"]["codigo"] == "INTENTOS_AGOTADOS"


def test_approval_idempotency(client):
    code = approval_code(client)

    first = approve(client, code)
    second = approve(client, code)

    assert first.status_code == 200
    assert first.json() == second.json()
    assert len(client.get("/api/movimientos").json()) == 1

    assert client.app.state.belo.saldo_alcancia("agente:001") == Dinero(8800)


def test_reject_operation(client):
    code = approval_code(client)

    response = client.post("/api/operaciones/operation-001/rechazar")

    assert response.status_code == 200
    assert response.json()["estado"] == "RECHAZADA"
    assert approve(client, code).status_code == 409


def test_changed_rules(client):
    code = approval_code(client)
    agents = client.app.state.agents
    agent = agents.obtener("001")

    agents.guardar(
        replace(
            agent,
            reglas=Reglas(tope_por_compra=Dinero(500)),
        )
    )

    response = approve(client, code)

    assert response.status_code == 409
    assert response.json()["error"]["codigo"] == "REGLAS_CAMBIARON"


def test_changed_price(client):
    code = approval_code(client)
    catalog = client.app.state.catalog

    catalog.product = replace(
        catalog.product,
        precio=Dinero(2000),
    )

    response = approve(client, code)

    assert response.status_code == 409
    assert response.json()["error"]["codigo"] == "PRODUCTO_CAMBIO"


def test_insufficient_balance(client):
    code = approval_code(client)

    previous = Operacion(
        id="previous-payment",
        tipo=TipoOperacion.COMPRA,
        monto=Dinero(9500),
        estado=EstadoOperacion.APROBADA,
        vence_en=datetime.now(UTC) + timedelta(minutes=15),
        clave_idempotencia="previous-key",
        agente_id="001",
    )

    client.app.state.belo.pagar(previous)

    response = approve(client, code)

    assert response.status_code == 409
    assert response.json()["error"]["codigo"] == "CUPO_INSUFICIENTE"


def test_movement_history(client):
    approve(client, approval_code(client))

    response = client.get(
        "/api/movimientos",
        params={"agente_id": "001"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_executed_operation(client):
    approve(client, approval_code(client))

    response = client.get(
        "/api/operaciones",
        params={"estado": "EJECUTADA"},
    )

    assert len(response.json()) == 1
    assert response.json()[0]["codigo_demo"] is None
