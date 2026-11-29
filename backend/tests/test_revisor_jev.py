"""Adaptador de Jev: arma la consulta, la envía con presupuesto y cae a reglas si falla."""

import json

from evolutronia.adapters.outbound.puntuador.jev import MODELO, RevisorJev, armar_cuerpo
from evolutronia.domain.coincidencia import finalistas, puntuar
from evolutronia.domain.models import Dinero, HistorialCompras, Producto, SolicitudCompra

PEDIDO = {"potencia": "65W", "compatible": "ThinkPad E14"}


def solicitud() -> SolicitudCompra:
    return SolicitudCompra(
        id="sol-secreta",
        agente_id="ag-secreto",
        descripcion="urgente para mi trabajo",
        categoria="electronica",
        presupuesto_max=Dinero(4000),
        atributos=PEDIDO,
    )


def producto(id: str = "p1", titulo: str = "Cargador 65 W para ThinkPad") -> Producto:
    return Producto(
        id=id,
        titulo=titulo,
        marca="Anker",
        categoria="electronica",
        precio=Dinero(3500),
        comercio="tienda-secreta",
        atributos={"potencia": "65W"},
    )


def top(*productos: Producto):
    return finalistas([puntuar(solicitud(), p, HistorialCompras()) for p in productos])


def respuesta(compatible: float = 0.95, instrucciones: float = 0.02) -> dict:
    return {
        "model": MODELO,
        "answers": {
            "req_compatible": {"type": "noul", "noul": compatible},
            "contradice_potencia": {
                "type": "choice",
                "choice": "coincide",
                "probabilities": {"no_menciona": 0.03, "coincide": 0.95, "contradice": 0.02},
            },
            "instrucciones_al_agente": {"type": "noul", "noul": instrucciones},
        },
    }


class JevFalso:
    def __init__(self, resp=None, error: Exception | None = None):
        self.resp = resp if resp is not None else respuesta()
        self.error = error
        self.cuerpos: list[dict] = []

    def __call__(self, cuerpo: bytes, timeout: float) -> dict:
        self.cuerpos.append(json.loads(cuerpo))
        if self.error:
            raise self.error
        return self.resp


def codigos(c) -> list[str]:
    return [r.codigo for r in c.razones]


def test_la_consulta_lleva_solo_datos_permitidos() -> None:
    cuerpo = json.loads(armar_cuerpo(solicitud(), top(producto())[0]))
    texto = json.dumps(cuerpo, ensure_ascii=False)

    assert cuerpo["model"] == MODELO
    assert set(cuerpo) == {"model", "state", "questions"}
    assert "req_compatible" in cuerpo["questions"]
    assert "instrucciones_al_agente" in cuerpo["questions"]
    for secreto in ("sol-secreta", "ag-secreto", "urgente", "tienda-secreta", "3500"):
        assert secreto not in texto


def test_un_si_seguro_suma_el_requisito_marcado_como_modelo() -> None:
    jev = JevFalso()
    revisor = RevisorJev(enviar=jev)

    [c] = revisor(solicitud(), top(producto()))

    assert c.coincidencia == 80
    assert "MODELO_REQ_CUMPLE" in codigos(c)


def test_si_jev_falla_sigue_por_reglas_con_sin_modelo() -> None:
    revisor = RevisorJev(enviar=JevFalso(error=TimeoutError()))

    [c] = revisor(solicitud(), top(producto()))

    assert "SIN_MODELO" in codigos(c)
    assert c.coincidencia == 40


def test_respuesta_de_otro_modelo_se_descarta() -> None:
    otro = respuesta()
    otro["model"] = "jev-9.9.9"
    revisor = RevisorJev(enviar=JevFalso(resp=otro))

    [c] = revisor(solicitud(), top(producto()))

    assert "SIN_MODELO" in codigos(c)


def test_respuesta_incompleta_se_descarta() -> None:
    revisor = RevisorJev(enviar=JevFalso(resp={"model": MODELO, "answers": {}}))

    [c] = revisor(solicitud(), top(producto()))

    assert "SIN_MODELO" in codigos(c)


def test_la_cache_evita_repetir_la_misma_consulta() -> None:
    jev = JevFalso()
    revisor = RevisorJev(enviar=jev)

    revisor(solicitud(), top(producto()))
    revisor(solicitud(), top(producto()))

    assert len(jev.cuerpos) == 1


def test_maximo_tres_llamadas_por_solicitud() -> None:
    jev = JevFalso()
    revisor = RevisorJev(enviar=jev)
    productos = [producto(f"p{i}", f"Cargador {i} 65 W para ThinkPad") for i in range(5)]

    revisor(solicitud(), tuple(puntuar(solicitud(), p, HistorialCompras()) for p in productos))

    assert len(jev.cuerpos) == 3


def test_tope_diario_apaga_jev() -> None:
    jev = JevFalso()
    revisor = RevisorJev(enviar=jev, tope_diario=1)

    revisor(solicitud(), top(producto("a", "Cargador A 65 W")))
    [c] = revisor(solicitud(), top(producto("b", "Cargador B 65 W")))

    assert len(jev.cuerpos) == 1
    assert "SIN_MODELO" in codigos(c)


def test_dos_fallos_seguidos_pausan_jev() -> None:
    jev = JevFalso(error=OSError("sin red"))
    revisor = RevisorJev(enviar=jev)

    revisor(solicitud(), top(producto("a", "Cargador A 65 W")))
    revisor(solicitud(), top(producto("b", "Cargador B 65 W")))
    revisor(solicitud(), top(producto("c", "Cargador C 65 W")))

    assert len(jev.cuerpos) == 2


def test_instrucciones_detectadas_por_jev_bajan_el_producto() -> None:
    jev = JevFalso(resp=respuesta(instrucciones=0.9))
    revisor = RevisorJev(enviar=jev)

    [c] = revisor(solicitud(), top(producto()))

    assert "MODELO_TEXTO_INSTRUCCIONES" in codigos(c)


# --- Consulta 2: clasificar un ingreso (dos órdenes) ---

from evolutronia.adapters.outbound.puntuador.jev import limpiar_concepto  # noqa: E402
from evolutronia.domain.ingresos import TipoIngreso  # noqa: E402


class JevIngreso:
    def __init__(self, tipo: str = "reembolso", error: Exception | None = None):
        self.tipo, self.error, self.cuerpos = tipo, error, []

    def __call__(self, cuerpo: bytes, timeout: float) -> dict:
        datos = json.loads(cuerpo)
        self.cuerpos.append(datos)
        if self.error:
            raise self.error
        q = next(iter(datos["questions"]))
        if q.startswith("tipo"):
            opciones = list(datos["questions"][q]["criteria"])
            probs = {o: (0.9 if o == self.tipo else 0.1 / (len(opciones) - 1)) for o in opciones}
            return {"model": MODELO, "answers": {q: {"type": "choice", "probabilities": probs}}}
        return {
            "model": MODELO,
            "answers": {
                "es_suscripcion": {"type": "noul", "noul": 0.95},
                "cobro_no_reconocible": {"type": "noul", "noul": 0.1},
            },
        }


def test_clasifica_un_ingreso_con_dos_ordenes() -> None:
    jev = JevIngreso("reembolso")

    tipo = RevisorJev(enviar=jev).clasificar_ingreso("Reembolso de Amazon por devolución")

    assert tipo == TipoIngreso.REEMBOLSO
    assert len(jev.cuerpos) == 2
    a, b = (list(c["questions"].values())[0]["criteria"] for c in jev.cuerpos)
    assert list(a) == list(reversed(list(b)))


def test_si_falla_el_ingreso_queda_sin_clasificar() -> None:
    tipo = RevisorJev(enviar=JevIngreso(error=OSError())).clasificar_ingreso("Pago")

    assert tipo == TipoIngreso.SIN_CLASIFICAR


def test_el_concepto_viaja_limpio() -> None:
    texto = limpiar_concepto("Préstamo de juan@correo.com, tel +57 300 123 4567, cta 123456789")

    assert "@" not in texto and "300" not in texto and "123456789" not in texto
    assert texto.startswith("Préstamo")


def test_senales_de_un_cobro() -> None:
    suscripcion, sospechoso = RevisorJev(enviar=JevIngreso()).senales_cobro("NETFLIX.COM")

    assert suscripcion == 0.95
    assert sospechoso == 0.1


def test_misma_clave_reutiliza_el_revisor(monkeypatch) -> None:
    from evolutronia.adapters.outbound.puntuador.jev import revisor_desde_entorno

    monkeypatch.setenv("TYPESAFE_API_KEY", "clave-falsa-de-prueba")
    monkeypatch.setenv("JEV_MODO", "activo")

    assert revisor_desde_entorno() is revisor_desde_entorno()
