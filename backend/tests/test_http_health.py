from evolutronia.adapters.inbound.http.app import crear_app


def test_health_responde_ok() -> None:
    cliente = crear_app().test_client()

    respuesta = cliente.get("/api/health")

    assert respuesta.status_code == 200
    assert respuesta.get_json() == {"estado": "ok"}
