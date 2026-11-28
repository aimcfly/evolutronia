import pytest
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app


@pytest.fixture
def client():
    with TestClient(crear_app()) as test_client:
        yield test_client


def money(amount, currency="USD"):
    return {"centavos": amount, "moneda": currency}


def rules():
    return {
        "tope_por_compra": money(5000),
        "umbral_coincidencia": 80,
        "automatico": False,
    }


def agent_data():
    return {
        "nombre": "Agente de compras",
        "cupo": money(10000),
        "reglas": rules(),
    }


def create_agent(client):
    response = client.post("/api/agentes", json=agent_data())
    assert response.status_code == 201
    return response.json()


def test_account_balance(client):
    response = client.get("/api/cuenta")

    assert response.status_code == 200
    assert response.json()["saldo_principal"] == money(100000)


def test_create_agent(client):
    agent = create_agent(client)

    assert agent["cupo_disponible"] == money(10000)
    assert agent["reglas"]["automatico"] is False

    account = client.get("/api/cuenta").json()

    assert account["saldo_principal"] == money(90000)


def test_list_agents(client):
    assert client.get("/api/agentes").json() == []

    agent = create_agent(client)

    assert client.get("/api/agentes").json() == [agent]


def test_get_agent(client):
    agent = create_agent(client)

    response = client.get(f"/api/agentes/{agent['id']}")

    assert response.status_code == 200
    assert response.json() == agent


def test_agent_not_found(client):
    response = client.get("/api/agentes/unknown")

    assert response.status_code == 404
    assert response.json()["error"]["codigo"] == "AGENTE_NO_ENCONTRADO"


def test_update_rules(client):
    agent = create_agent(client)
    updated = rules()
    updated["tope_por_compra"] = money(3000)

    response = client.put(
        f"/api/agentes/{agent['id']}/reglas",
        json=updated,
    )

    assert response.status_code == 200
    assert response.json()["reglas"]["tope_por_compra"] == money(3000)


def test_invalid_automatic_rules(client):
    agent = create_agent(client)
    updated = rules()
    updated["automatico"] = True

    response = client.put(
        f"/api/agentes/{agent['id']}/reglas",
        json=updated,
    )

    assert response.status_code == 422
    assert response.json()["error"]["codigo"] == "REGLAS_INVALIDAS"


def test_fund_agent(client):
    agent = create_agent(client)

    response = client.post(
        f"/api/agentes/{agent['id']}/cupo",
        json={"monto": money(5000)},
    )

    assert response.status_code == 200
    assert response.json()["cupo_disponible"] == money(15000)

    account = client.get("/api/cuenta").json()

    assert account["saldo_principal"] == money(85000)


def test_insufficient_balance(client):
    data = agent_data()
    data["cupo"] = money(200000)

    response = client.post("/api/agentes", json=data)

    assert response.status_code == 409
    assert response.json()["error"]["codigo"] == "SALDO_INSUFICIENTE"
    assert client.get("/api/agentes").json() == []
    assert client.get("/api/cuenta").json()["saldo_principal"] == money(100000)


@pytest.mark.parametrize("amount", [-100, 0, 1.5, True])
def test_invalid_funding(client, amount):
    agent = create_agent(client)

    response = client.post(
        f"/api/agentes/{agent['id']}/cupo",
        json={"monto": money(amount)},
    )

    assert response.status_code == 422


def test_currency_mismatch(client):
    agent = create_agent(client)

    response = client.post(
        f"/api/agentes/{agent['id']}/cupo",
        json={"monto": money(1000, "COP")},
    )

    assert response.status_code == 422


def test_funding_idempotency(client):
    agent = create_agent(client)
    url = f"/api/agentes/{agent['id']}/cupo"
    headers = {"Idempotency-Key": "fund-001"}
    body = {"monto": money(5000)}

    first = client.post(url, json=body, headers=headers)
    second = client.post(url, json=body, headers=headers)

    assert first.status_code == 200
    assert first.json() == second.json()
    assert second.json()["cupo_disponible"] == money(15000)


def test_creation_idempotency(client):
    headers = {"Idempotency-Key": "create-001"}

    first = client.post(
        "/api/agentes",
        json=agent_data(),
        headers=headers,
    )

    second = client.post(
        "/api/agentes",
        json=agent_data(),
        headers=headers,
    )

    assert first.status_code == 201
    assert first.json() == second.json()
    assert len(client.get("/api/agentes").json()) == 1


def test_creation_idempotency_conflict(client):
    headers = {"Idempotency-Key": "create-001"}

    client.post("/api/agentes", json=agent_data(), headers=headers)

    data = agent_data()
    data["cupo"] = money(20000)

    response = client.post(
        "/api/agentes",
        json=data,
        headers=headers,
    )

    assert response.status_code == 409
