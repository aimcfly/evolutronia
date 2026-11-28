from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app


def test_health_responde_ok() -> None:
    cliente = TestClient(crear_app())

    respuesta = cliente.get("/api/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}
