"""Skill de ventas: validar el pago y decidir el despacho. Ver docs/conceptos/skill-ventas.md."""

import hashlib
import hmac

from evolutronia.domain.models import Dinero
from evolutronia.domain.ventas import (
    AvisoPago,
    EstadoPedido,
    Pedido,
    decidir_despacho,
    firma_valida,
)

SECRETO = b"secreto-de-prueba"


def usd(dolares: float) -> Dinero:
    return Dinero(round(dolares * 100))


def firmar(cuerpo: bytes, secreto: bytes = SECRETO) -> str:
    return hmac.new(secreto, cuerpo, hashlib.sha256).hexdigest()


def pedido(precio: float = 49.40, costo: float = 30, estado=EstadoPedido.ESPERANDO_PAGO) -> Pedido:
    return Pedido(
        id="ped-1",
        producto="Audífonos inalámbricos X",
        precio=usd(precio),
        costo_proveedor=usd(costo),
        estado=estado,
    )


def aviso(monto: float = 49.40, pedido_id: str = "ped-1", referencia: str = "pago-1") -> AvisoPago:
    return AvisoPago(pedido_id=pedido_id, monto=usd(monto), referencia=referencia)


def codigos(decision) -> set[str]:
    return {r.codigo for r in decision.razones}


# --- Firma del aviso (webhook) ---


def test_firma_correcta_es_valida() -> None:
    cuerpo = b'{"pedido_id":"ped-1"}'

    assert firma_valida(cuerpo, firmar(cuerpo), SECRETO)


def test_firma_de_otro_cuerpo_no_es_valida() -> None:
    assert not firma_valida(b'{"monto":9999}', firmar(b'{"monto":1}'), SECRETO)


def test_firma_con_otro_secreto_no_es_valida() -> None:
    cuerpo = b"x"

    assert not firma_valida(cuerpo, firmar(cuerpo, b"otro"), SECRETO)


def test_firma_vacia_o_rara_no_es_valida() -> None:
    assert not firma_valida(b"x", "", SECRETO)
    assert not firma_valida(b"x", "no-hex", SECRETO)


def test_sin_secreto_configurado_nunca_es_valida() -> None:
    assert not firma_valida(b"x", firmar(b"x", b""), b"")


# --- Decisión de despacho ---


def test_pago_completo_y_firmado_despacha() -> None:
    d = decidir_despacho(pedido(), aviso(), firma_ok=True, referencias_procesadas=frozenset())

    assert d.despachar is True
    assert d.pago_proveedor == usd(30)
    assert d.ganancia == usd(19.40)
    assert "PAGO_CONFIRMADO" in codigos(d)


def test_sin_firma_valida_no_despacha() -> None:
    d = decidir_despacho(pedido(), aviso(), firma_ok=False, referencias_procesadas=frozenset())

    assert d.despachar is False
    assert d.pago_proveedor is None
    assert "FIRMA_INVALIDA" in codigos(d)


def test_aviso_de_otro_pedido_no_despacha() -> None:
    d = decidir_despacho(
        pedido(), aviso(pedido_id="ped-2"), firma_ok=True, referencias_procesadas=frozenset()
    )

    assert d.despachar is False
    assert "PEDIDO_DISTINTO" in codigos(d)


def test_pago_menor_al_precio_no_despacha() -> None:
    d = decidir_despacho(
        pedido(), aviso(monto=49.39), firma_ok=True, referencias_procesadas=frozenset()
    )

    assert d.despachar is False
    assert "MONTO_INSUFICIENTE" in codigos(d)


def test_pago_en_otra_moneda_no_despacha() -> None:
    a = AvisoPago(pedido_id="ped-1", monto=Dinero(4940, "COP"), referencia="pago-1")

    d = decidir_despacho(pedido(), a, firma_ok=True, referencias_procesadas=frozenset())

    assert d.despachar is False
    assert "MONEDA_DISTINTA" in codigos(d)


def test_el_mismo_pago_dos_veces_no_despacha_dos_veces() -> None:
    d = decidir_despacho(
        pedido(), aviso(), firma_ok=True, referencias_procesadas=frozenset({"pago-1"})
    )

    assert d.despachar is False
    assert d.pago_proveedor is None
    assert "PAGO_YA_PROCESADO" in codigos(d)


def test_pedido_ya_despachado_no_se_despacha_otra_vez() -> None:
    p = pedido(estado=EstadoPedido.DESPACHADO)

    d = decidir_despacho(
        p, aviso(referencia="pago-2"), firma_ok=True, referencias_procesadas=frozenset()
    )

    assert d.despachar is False
    assert "PEDIDO_YA_DESPACHADO" in codigos(d)


def test_nunca_paga_al_proveedor_mas_de_lo_que_cobro() -> None:
    p = pedido(precio=20, costo=25)

    d = decidir_despacho(p, aviso(monto=20), firma_ok=True, referencias_procesadas=frozenset())

    assert d.despachar is False
    assert d.pago_proveedor is None
    assert "COSTO_SUPERA_COBRO" in codigos(d)


def test_pago_de_mas_despacha_y_lo_informa() -> None:
    d = decidir_despacho(
        pedido(), aviso(monto=50), firma_ok=True, referencias_procesadas=frozenset()
    )

    assert d.despachar is True
    assert d.ganancia == usd(20)
    assert "PAGO_MAYOR_AL_PRECIO" in codigos(d)


def test_acumula_todas_las_razones_de_rechazo() -> None:
    d = decidir_despacho(
        pedido(),
        aviso(monto=1, pedido_id="otro"),
        firma_ok=False,
        referencias_procesadas=frozenset(),
    )

    assert {"FIRMA_INVALIDA", "PEDIDO_DISTINTO", "MONTO_INSUFICIENTE"} <= codigos(d)


def test_cada_razon_trae_texto_para_el_vendedor() -> None:
    d = decidir_despacho(pedido(), aviso(), firma_ok=True, referencias_procesadas=frozenset())

    assert all(r.texto for r in d.razones)
    assert "19,40" in " ".join(r.texto for r in d.razones)
