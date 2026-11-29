import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.compras import router
from evolutronia.adapters.outbound.belo.simulado import (
    SimulatedBeloGateway,
)
from evolutronia.application.compras import PurchaseService
from evolutronia.domain.models import (
    CuentaAgente,
    Dinero,
    HistorialCompras,
    Producto,
    Reglas,
    SituacionFinanciera,
)


class TestAgents:
    __test__ = False

    def obtener(self, agent_id):
        if agent_id != "001":
            return None

        return CuentaAgente(
            id="001",
            nombre="Electrónica",
            cupo_disponible=Dinero(10000),
            reglas=Reglas(
                tope_por_compra=Dinero(5000),
                categorias_permitidas=frozenset({"electronica"}),
                comercios_vinculados=frozenset({"DemoStore"}),
            ),
        )


class TestCatalog:
    __test__ = False

    def buscar(self, request):
        return [
            Producto(
                id="esp32-001",
                titulo="ESP32 DevKit",
                marca="Espressif",
                categoria="electronica",
                precio=Dinero(1200),
                comercio="DemoStore",
                atributos={"wifi": "si", "bluetooth": "si"},
            ),
            Producto(
                id="esp32-002",
                titulo="ESP32-S3",
                marca="Espressif",
                categoria="electronica",
                precio=Dinero(1900),
                comercio="DemoStore",
                atributos={"wifi": "si", "bluetooth": "si"},
            ),
            Producto(
                id="esp32-003",
                titulo="ESP32 industrial",
                marca="Espressif",
                categoria="electronica",
                precio=Dinero(15000),
                comercio="DemoStore",
            ),
        ]


class TestOperations:
    __test__ = False

    def __init__(self):
        self.operations = {}

    def obtener(self, operation_id):
        return self.operations.get(operation_id)

    def guardar(self, operation):
        self.operations[operation.id] = operation


class TestMovements:
    __test__ = False

    def listar(self):
        return []

    def historial_compras(self, agent_id):
        return HistorialCompras()


class TestFinances:
    __test__ = False

    def situacion_del_mes(self):
        return SituacionFinanciera(
            ingresos_del_mes=Dinero(100000),
            obligaciones_reservadas=Dinero(30000),
            gastado_en_el_mes=Dinero(10000),
        )


class TestExplainer:
    __test__ = False

    def explicar(self, request, decision):
        return " ".join(reason.texto for reason in decision.razones)


@pytest.fixture
def client():
    belo = SimulatedBeloGateway(Dinero(100000))
    belo.mover_a_alcancia(
        "agente:001",
        Dinero(10000),
        "fund-001",
    )

    app = FastAPI()

    app.state.purchase_service = PurchaseService(
        belo=belo,
        agents=TestAgents(),
        catalog=TestCatalog(),
        operations=TestOperations(),
        movements=TestMovements(),
        finances=TestFinances(),
        explainer=TestExplainer(),
    )

    app.state.belo = belo
    app.include_router(router)

    with TestClient(app) as test_client:
        yield test_client


def purchase_data(budget=5000):
    return {
        "descripcion": "Microcontrolador con Wi-Fi y Bluetooth",
        "categoria": "electronica",
        "presupuesto_max": {
            "centavos": budget,
            "moneda": "USD",
        },
        "atributos": {
            "wifi": "si",
            "bluetooth": "si",
        },
    }


def test_purchase_candidates(client):
    response = client.post(
        "/api/agentes/001/solicitudes",
        json=purchase_data(),
    )

    assert response.status_code == 201

    data = response.json()
    decision = data["decision"]

    assert decision["veredicto"] == "PEDIR_APROBACION"
    assert decision["elegido"]["producto"]["id"] == "esp32-001"
    assert len(decision["alternativas"]) == 1
    assert data["operacion"]["estado"] == "PENDIENTE"
    assert data["operacion"]["monto"]["centavos"] == 1200


def test_no_payment_without_approval(client):
    client.post(
        "/api/agentes/001/solicitudes",
        json=purchase_data(),
    )

    balance = client.app.state.belo.saldo_alcancia("agente:001")

    assert balance.centavos == 10000


def test_insufficient_budget(client):
    response = client.post(
        "/api/agentes/001/solicitudes",
        json=purchase_data(500),
    )

    data = response.json()

    assert response.status_code == 201
    assert data["decision"]["veredicto"] == "RECHAZAR"
    assert data["operacion"] is None
    assert data["movimiento"] is None


def test_get_purchase(client):
    created = client.post(
        "/api/agentes/001/solicitudes",
        json=purchase_data(),
    ).json()

    response = client.get(f"/api/solicitudes/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_unknown_agent(client):
    response = client.post(
        "/api/agentes/unknown/solicitudes",
        json=purchase_data(),
    )

    assert response.status_code == 404


def test_unknown_purchase(client):
    response = client.get("/api/solicitudes/unknown")

    assert response.status_code == 404


def test_invalid_budget(client):
    response = client.post(
        "/api/agentes/001/solicitudes",
        json=purchase_data(0),
    )

    assert response.status_code == 422


def test_purchase_idempotency(client):
    headers = {"Idempotency-Key": "purchase-001"}
    url = "/api/agentes/001/solicitudes"

    first = client.post(
        url,
        json=purchase_data(),
        headers=headers,
    )

    second = client.post(
        url,
        json=purchase_data(),
        headers=headers,
    )

    assert first.status_code == 201
    assert first.json() == second.json()


def test_purchase_idempotency_conflict(client):
    headers = {"Idempotency-Key": "purchase-001"}
    url = "/api/agentes/001/solicitudes"

    client.post(
        url,
        json=purchase_data(),
        headers=headers,
    )

    response = client.post(
        url,
        json=purchase_data(3000),
        headers=headers,
    )

    assert response.status_code == 409
