"""Botón de pánico: congelar y descongelar el agente."""

from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app


def crear_agente(c: TestClient) -> str:
    r = c.post(
        "/api/agentes",
        json={
            "nombre": "Compras",
            "cupo": {"centavos": 10_000, "moneda": "USD"},
            "reglas": {
                "tope_por_compra": {"centavos": 5_000, "moneda": "USD"},
                "umbral_coincidencia": 80,
                "automatico": False,
            },
        },
    )
    assert r.status_code in (200, 201), r.text
    return r.json()["id"]


def test_congelar_y_descongelar() -> None:
    c = TestClient(crear_app())
    agente = crear_agente(c)

    r = c.post(f"/api/agentes/{agente}/congelar")
    assert r.status_code == 200
    assert r.json() == {"agente_id": agente, "congelado": True}

    r = c.post(f"/api/agentes/{agente}/descongelar")
    assert r.json() == {"agente_id": agente, "congelado": False}


def test_congelar_un_agente_que_no_existe() -> None:
    c = TestClient(crear_app())

    assert c.post("/api/agentes/no-existe/congelar").status_code == 404


def test_cambiar_reglas_no_descongela_al_agente() -> None:
    c = TestClient(crear_app())
    agente = crear_agente(c)
    c.post(f"/api/agentes/{agente}/congelar")

    r = c.put(
        f"/api/agentes/{agente}/reglas",
        json={
            "tope_por_compra": {"centavos": 3_000, "moneda": "USD"},
            "umbral_coincidencia": 70,
            "automatico": False,
        },
    )

    assert r.status_code == 200
    reglas = c.get(f"/api/agentes/{agente}").json()["reglas"]
    assert reglas["congelado"] is True
    assert reglas["tope_por_compra"]["centavos"] == 3_000
