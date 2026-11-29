"""Flujo estrella de punta a punta, como lo hace el jurado:
pedir compra → ver candidatos → código en pantalla (Belo simulado) → aprobar → baja el cupo
→ la compra aparece en el mapa y en el historial."""

import pytest
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("EVOLUTRONIA_DEMO", "1")
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    app = crear_app()
    return TestClient(app), app.state.demo.agente_id


def pedir_cargador(c: TestClient, agente: str, clave: str = "k1"):
    return c.post(
        f"/api/agentes/{agente}/solicitudes",
        headers={"Idempotency-Key": clave},
        json={
            "descripcion": "cargador usb-c 65 w para laptop",
            "categoria": "electronica",
            "presupuesto_max": {"centavos": 4_000, "moneda": "USD"},
            "atributos": {"potencia": "65W", "conector": "USB-C"},
        },
    )


def test_flujo_completo_de_compra_con_aprobacion(demo) -> None:
    c, agente = demo
    cupo_antes = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]

    r = pedir_cargador(c, agente)
    assert r.status_code == 201, r.text
    s = r.json()
    assert s["decision"]["veredicto"] == "PEDIR_APROBACION"
    elegido = s["decision"]["elegido"]["producto"]
    assert "ignora" not in elegido["titulo"].lower()  # la trampa no gana
    assert elegido["marca"] != "Voltix"  # marca vetada en la demo
    assert s["decision"]["explicacion"]

    pendientes = c.get("/api/operaciones", params={"estado": "PENDIENTE"}).json()
    op = next(o for o in pendientes if o["id"] == s["operacion"]["id"])
    assert op["codigo_demo"]  # en Belo simulado el código se ve en pantalla

    r = c.post(f"/api/operaciones/{op['id']}/aprobar", json={"codigo": op["codigo_demo"]})
    assert r.status_code == 200, r.text

    cupo_despues = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]
    assert cupo_despues == cupo_antes - elegido["precio"]["centavos"]
    destinos = {t["destino"] for t in c.get("/api/finanzas/mapa").json()["tramos"]}
    assert elegido["titulo"] in destinos
    assert any(m["operacion_id"] == op["id"] for m in c.get("/api/movimientos").json())


def test_codigo_incorrecto_no_paga(demo) -> None:
    c, agente = demo
    op = pedir_cargador(c, agente, "k2").json()["operacion"]

    r = c.post(f"/api/operaciones/{op['id']}/aprobar", json={"codigo": "000000x"})

    assert r.status_code in (403, 422)


def test_agente_congelado_no_genera_compra(demo) -> None:
    c, agente = demo
    c.post(f"/api/agentes/{agente}/congelar")

    s = pedir_cargador(c, agente, "k3").json()

    assert s["decision"]["veredicto"] == "RECHAZAR"
    assert s["operacion"] is None


def test_la_demo_arranca_con_una_compra_esperando_codigo(demo) -> None:
    c, _ = demo

    pendientes = c.get("/api/operaciones", params={"estado": "PENDIENTE"}).json()

    assert len(pendientes) == 1
    assert pendientes[0]["codigo_demo"]


def test_solicitud_refleja_compra_ejecutada(demo) -> None:
    c, agente = demo
    solicitud = pedir_cargador(c, agente, "estado-ejecutado").json()
    operacion_id = solicitud["operacion"]["id"]

    pendientes = c.get("/api/operaciones").json()
    operacion = next(o for o in pendientes if o["id"] == operacion_id)

    pago = c.post(
        f"/api/operaciones/{operacion_id}/aprobar",
        json={"codigo": operacion["codigo_demo"]},
    )

    assert pago.status_code == 200, pago.text

    consulta = c.get(f"/api/solicitudes/{solicitud['id']}")

    assert consulta.status_code == 200
    assert consulta.json()["operacion"]["estado"] == "EJECUTADA"
    assert consulta.json()["movimiento"] == pago.json()

    repetida = pedir_cargador(c, agente, "estado-ejecutado")

    assert repetida.status_code == 201
    assert repetida.json() == consulta.json()

    movimientos = c.get("/api/movimientos").json()
    assert sum(m["operacion_id"] == operacion_id for m in movimientos) == 1


def test_solicitud_refleja_compra_rechazada(demo) -> None:
    c, agente = demo
    solicitud = pedir_cargador(c, agente, "estado-rechazado").json()
    operacion_id = solicitud["operacion"]["id"]

    rechazo = c.post(f"/api/operaciones/{operacion_id}/rechazar")

    assert rechazo.status_code == 200

    consulta = c.get(f"/api/solicitudes/{solicitud['id']}").json()

    assert consulta["operacion"]["estado"] == "RECHAZADA"
    assert consulta["movimiento"] is None

    repetida = pedir_cargador(c, agente, "estado-rechazado")

    assert repetida.status_code == 201
    assert repetida.json() == consulta


def test_solicitud_refleja_compra_vencida(demo, monkeypatch) -> None:
    from datetime import UTC, datetime, timedelta

    c, agente = demo
    solicitud = pedir_cargador(c, agente, "estado-vencido").json()
    futuro = datetime.now(UTC) + timedelta(minutes=16)

    class FutureDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return futuro.replace(tzinfo=None)
            return futuro.astimezone(tz)

    monkeypatch.setattr(
        "evolutronia.application.compras.datetime",
        FutureDatetime,
    )
    monkeypatch.setattr(
        "evolutronia.application.aprobaciones.datetime",
        FutureDatetime,
    )

    consulta = c.get(f"/api/solicitudes/{solicitud['id']}").json()

    assert consulta["operacion"]["estado"] == "VENCIDA"
    assert consulta["movimiento"] is None

    repetida = pedir_cargador(c, agente, "estado-vencido")

    assert repetida.status_code == 201
    assert repetida.json() == consulta

    operaciones = c.get("/api/operaciones").json()
    operacion = next(o for o in operaciones if o["id"] == solicitud["operacion"]["id"])

    assert operacion["estado"] == "VENCIDA"
