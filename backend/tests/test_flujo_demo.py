"""Flujo estrella de punta a punta, como lo hace el jurado:
pedir compra → ver candidatos → código en pantalla (Belo simulado) → aprobar → baja el cupo
→ la compra aparece en el mapa y en el historial."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier, Event

import pytest
from fastapi.testclient import TestClient

from evolutronia.adapters.inbound.http.app import crear_app
from evolutronia.domain.models import Dinero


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


def test_recuperar_registro_financiero_tras_fallo(demo, monkeypatch) -> None:
    c, agente = demo

    finanzas = c.app.state.finanzas
    original_register = finanzas.registrar_gasto

    gastos_antes = c.get("/api/finanzas").json()["gastado_en_el_mes"]["centavos"]

    cupo_antes = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]

    operacion = c.get("/api/operaciones").json()[0]
    operacion_id = operacion["id"]
    monto = operacion["monto"]["centavos"]

    def failing_register(*args, **kwargs):
        raise RuntimeError("Simulated financial registration failure")

    monkeypatch.setattr(
        finanzas,
        "registrar_gasto",
        failing_register,
    )

    url = f"/api/operaciones/{operacion_id}/aprobar"
    body = {"codigo": operacion["codigo_demo"]}

    with pytest.raises(RuntimeError):
        c.post(url, json=body)

    cupo_despues = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]

    assert cupo_despues == cupo_antes - monto

    monkeypatch.setattr(
        finanzas,
        "registrar_gasto",
        original_register,
    )

    retry = c.post(url, json=body)

    assert retry.status_code == 200

    gastos_despues = c.get("/api/finanzas").json()["gastado_en_el_mes"]["centavos"]

    assert gastos_despues == gastos_antes + monto

    cupo_final = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]

    assert cupo_final == cupo_despues

    movimientos = c.get("/api/movimientos").json()

    assert sum(m["operacion_id"] == operacion_id for m in movimientos) == 1


def test_no_duplicar_gasto_tras_fallo_parcial(demo, monkeypatch) -> None:
    c, agente = demo
    finanzas = c.app.state.finanzas
    original_register = finanzas.registrar_gasto

    gastos_antes = c.get("/api/finanzas").json()["gastado_en_el_mes"]["centavos"]

    cupo_antes = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]

    operacion = c.get("/api/operaciones").json()[0]
    operacion_id = operacion["id"]
    monto = operacion["monto"]["centavos"]

    def partial_failure(*args, **kwargs):
        original_register(*args, **kwargs)
        raise RuntimeError("Failure after financial registration")

    monkeypatch.setattr(
        finanzas,
        "registrar_gasto",
        partial_failure,
    )

    url = f"/api/operaciones/{operacion_id}/aprobar"
    body = {"codigo": operacion["codigo_demo"]}

    with pytest.raises(RuntimeError):
        c.post(url, json=body)

    monkeypatch.setattr(
        finanzas,
        "registrar_gasto",
        original_register,
    )

    retry = c.post(url, json=body)

    assert retry.status_code == 200

    gastos_finales = c.get("/api/finanzas").json()["gastado_en_el_mes"]["centavos"]

    cupo_final = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]

    assert cupo_final == cupo_antes - monto
    assert gastos_finales == gastos_antes + monto

    movimientos = c.get("/api/movimientos").json()

    assert sum(m["operacion_id"] == operacion_id for m in movimientos) == 1


def test_aprobaciones_concurrentes_no_duplican_gasto(demo) -> None:
    c, agente = demo

    gastos_antes = c.get("/api/finanzas").json()["gastado_en_el_mes"]["centavos"]

    cupo_antes = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]

    operacion = c.get("/api/operaciones").json()[0]
    operacion_id = operacion["id"]
    monto = operacion["monto"]["centavos"]

    url = f"/api/operaciones/{operacion_id}/aprobar"
    body = {"codigo": operacion["codigo_demo"]}

    barrier = Barrier(4)

    def approve():
        barrier.wait(timeout=5)
        return c.post(url, json=body)

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(approve) for _ in range(4)]
        responses = [future.result(timeout=10) for future in futures]

    assert all(r.status_code == 200 for r in responses)
    assert all(r.json() == responses[0].json() for r in responses)

    gastos_finales = c.get("/api/finanzas").json()["gastado_en_el_mes"]["centavos"]

    cupo_final = c.get(f"/api/agentes/{agente}").json()["cupo_disponible"]["centavos"]

    assert gastos_finales == gastos_antes + monto
    assert cupo_final == cupo_antes - monto

    movimientos = c.get("/api/movimientos").json()

    assert sum(m["operacion_id"] == operacion_id for m in movimientos) == 1


def test_compras_concurrentes_revalidan_finanzas(demo, monkeypatch) -> None:
    c, agente = demo
    finanzas = c.app.state.finanzas

    primera = c.get("/api/operaciones").json()[0]
    monto = primera["monto"]["centavos"]

    funding = c.post(
        f"/api/agentes/{agente}/cupo",
        json={"monto": {"centavos": 4000, "moneda": "USD"}},
    )
    assert funding.status_code == 200, funding.text

    original_situation = finanzas.situacion_del_mes
    initial = original_situation()

    obligaciones = Dinero(
        initial.ingresos_del_mes.centavos - initial.gastado_en_el_mes.centavos - monto,
        "USD",
    )

    def limited_situation():
        return replace(
            original_situation(),
            obligaciones_reservadas=obligaciones,
        )

    monkeypatch.setattr(
        finanzas,
        "situacion_del_mes",
        limited_situation,
    )

    solicitud = pedir_cargador(c, agente, "segunda-compra")
    assert solicitud.status_code == 201

    segunda_id = solicitud.json()["operacion"]["id"]
    segunda = next(o for o in c.get("/api/operaciones").json() if o["id"] == segunda_id)

    registration_started = Event()
    release_registration = Event()
    second_finished = Event()

    original_register = finanzas.registrar_gasto

    def paused_register(*args, **kwargs):
        if kwargs.get("operacion_id") == primera["id"]:
            registration_started.set()
            assert release_registration.wait(timeout=10)

        return original_register(*args, **kwargs)

    monkeypatch.setattr(
        finanzas,
        "registrar_gasto",
        paused_register,
    )

    def approve(operation):
        return c.post(
            f"/api/operaciones/{operation['id']}/aprobar",
            json={"codigo": operation["codigo_demo"]},
        )

    def approve_second():
        try:
            return approve(segunda)
        finally:
            second_finished.set()

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(approve, primera)

        try:
            assert registration_started.wait(timeout=5)
            second = executor.submit(approve_second)
            second_finished.wait(timeout=1)
        finally:
            release_registration.set()

        first_response = first.result(timeout=10)
        second_response = second.result(timeout=10)

    assert first_response.status_code == 200
    assert second_response.status_code == 409

    assert second_response.json()["error"]["codigo"] == "SITUACION_FINANCIERA_CAMBIO"

    assert (
        original_situation().gastado_en_el_mes.centavos
        == initial.gastado_en_el_mes.centavos + monto
    )
