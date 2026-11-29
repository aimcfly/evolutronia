"""Botón de pánico: congelar y descongelar el agente."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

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


def test_cambiar_reglas_concurrentemente_no_descongela(monkeypatch) -> None:
    app = crear_app()
    c = TestClient(app)
    agente = crear_agente(c)

    servicio = app.state.agent_service
    original_update = servicio.update_rules

    started = Event()
    resume = Event()

    def paused_update(agent_id, rules):
        if rules.tope_por_compra.centavos == 3000:
            started.set()
            assert resume.wait(timeout=5)

        return original_update(agent_id, rules)

    monkeypatch.setattr(
        servicio,
        "update_rules",
        paused_update,
    )

    def change_rules():
        return c.put(
            f"/api/agentes/{agente}/reglas",
            json={
                "tope_por_compra": {
                    "centavos": 3000,
                    "moneda": "USD",
                },
                "umbral_coincidencia": 70,
                "automatico": False,
            },
        )

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(change_rules)

        try:
            assert started.wait(timeout=5)

            freeze = c.post(f"/api/agentes/{agente}/congelar")

            assert freeze.status_code == 200
        finally:
            resume.set()

        assert future.result(timeout=5).status_code == 200

    reglas = c.get(f"/api/agentes/{agente}").json()["reglas"]

    assert reglas["tope_por_compra"]["centavos"] == 3000
    assert reglas["congelado"] is True


def test_congelacion_concurrente_con_pago(monkeypatch) -> None:
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)

    app = crear_app()
    c = TestClient(app)

    agente = app.state.demo.agente_id
    operacion = c.get("/api/operaciones").json()[0]

    payment_started = Event()
    resume_payment = Event()
    freeze_started = Event()
    freeze_finished = Event()

    original_pay = app.state.belo.pagar
    original_freeze = app.state.agent_service.set_frozen

    def paused_pay(operation):
        payment_started.set()
        assert resume_payment.wait(timeout=5)
        return original_pay(operation)

    def tracked_freeze(agent_id, frozen):
        freeze_started.set()
        result = original_freeze(agent_id, frozen)
        freeze_finished.set()
        return result

    monkeypatch.setattr(
        app.state.belo,
        "pagar",
        paused_pay,
    )

    monkeypatch.setattr(
        app.state.agent_service,
        "set_frozen",
        tracked_freeze,
    )

    def approve():
        return TestClient(app).post(
            f"/api/operaciones/{operacion['id']}/aprobar",
            json={"codigo": operacion["codigo_demo"]},
        )

    def freeze():
        return TestClient(app).post(f"/api/agentes/{agente}/congelar")

    with ThreadPoolExecutor(max_workers=2) as executor:
        payment = executor.submit(approve)

        try:
            assert payment_started.wait(timeout=5)

            freezing = executor.submit(freeze)
            assert freeze_started.wait(timeout=5)

            assert not freeze_finished.wait(timeout=1)
        finally:
            resume_payment.set()

        assert payment.result(timeout=5).status_code == 200
        assert freezing.result(timeout=5).status_code == 200

    reglas = c.get(f"/api/agentes/{agente}").json()["reglas"]

    assert reglas["congelado"] is True
