"""Skill de ventas: validar el pago de un pedido y decidir el despacho.

Reglas que no se negocian (docs/conceptos/skill-ventas.md):
1. Sin un aviso de pago con firma válida no hay despacho. Un comprobante que
   mande el comprador no cuenta.
2. Nunca se le paga al proveedor más de lo que se cobró.
3. Un pago se procesa una sola vez, y un pedido se despacha una sola vez.

Código puro: la firma se verifica con HMAC-SHA256 y el secreto llega como dato.
El caso de uso guarda las referencias procesadas y ejecuta el pago y el despacho.
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from enum import StrEnum

from evolutronia.domain.models import Dinero, Razon


class EstadoPedido(StrEnum):
    ESPERANDO_PAGO = "ESPERANDO_PAGO"
    DESPACHADO = "DESPACHADO"


@dataclass(frozen=True)
class Pedido:
    id: str
    producto: str
    precio: Dinero  # lo que paga el comprador (precio con Belo)
    costo_proveedor: Dinero  # lo que se le paga a la plataforma de dropshipping
    estado: EstadoPedido = EstadoPedido.ESPERANDO_PAGO


@dataclass(frozen=True)
class AvisoPago:
    """Lo que trae el webhook de Belo, ya leído. La firma se valida aparte."""

    pedido_id: str
    monto: Dinero
    referencia: str  # identificador único del pago en Belo


@dataclass(frozen=True)
class DecisionVenta:
    despachar: bool
    razones: tuple[Razon, ...]
    pago_proveedor: Dinero | None = None
    ganancia: Dinero | None = None  # entra como ingreso y pasa por el reparto


def firma_valida(cuerpo: bytes, firma: str, secreto: bytes) -> bool:
    """HMAC-SHA256 del cuerpo, en hexadecimal, comparado en tiempo constante."""
    if not secreto or not firma:
        return False
    esperada = hmac.new(secreto, cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, firma.strip().lower())


def decidir_despacho(
    pedido: Pedido,
    aviso: AvisoPago,
    *,
    firma_ok: bool,
    referencias_procesadas: frozenset[str],
) -> DecisionVenta:
    if aviso.referencia in referencias_procesadas:
        return DecisionVenta(
            False,
            (_no("PAGO_YA_PROCESADO", "Este pago ya se había registrado; no se repite nada."),),
        )

    razones: list[Razon] = []
    if not firma_ok:
        razones.append(
            _no("FIRMA_INVALIDA", "El aviso de pago no viene firmado por Belo; no se despacha.")
        )
    if aviso.pedido_id != pedido.id:
        razones.append(_no("PEDIDO_DISTINTO", "El pago corresponde a otro pedido."))
    if pedido.estado == EstadoPedido.DESPACHADO:
        razones.append(_no("PEDIDO_YA_DESPACHADO", "Este pedido ya se había despachado."))

    if aviso.monto.moneda != pedido.precio.moneda:
        razones.append(
            _no(
                "MONEDA_DISTINTA",
                f"Pagaron en {aviso.monto.moneda} y el precio está en {pedido.precio.moneda}.",
            )
        )
        return DecisionVenta(False, tuple(razones))

    if aviso.monto < pedido.precio:
        razones.append(
            _no(
                "MONTO_INSUFICIENTE",
                f"Pagaron {_fmt(aviso.monto)} y el precio es {_fmt(pedido.precio)}.",
            )
        )
    if aviso.monto < pedido.costo_proveedor:
        razones.append(
            _no(
                "COSTO_SUPERA_COBRO",
                f"El proveedor cobra {_fmt(pedido.costo_proveedor)} y se cobró "
                f"{_fmt(aviso.monto)}; nunca se paga más de lo cobrado.",
            )
        )

    if razones:
        return DecisionVenta(False, tuple(razones))

    ganancia = aviso.monto - pedido.costo_proveedor
    ok = [
        Razon(
            "PAGO_CONFIRMADO",
            f"Belo confirmó el pago de {_fmt(aviso.monto)}. Se le pagan "
            f"{_fmt(pedido.costo_proveedor)} al proveedor y ganas {_fmt(ganancia)}.",
            cumple=True,
        )
    ]
    if pedido.precio < aviso.monto:
        ok.append(
            Razon(
                "PAGO_MAYOR_AL_PRECIO",
                f"Pagaron {_fmt(aviso.monto)}, más que el precio de {_fmt(pedido.precio)}.",
                cumple=True,
            )
        )
    return DecisionVenta(True, tuple(ok), pedido.costo_proveedor, ganancia)


def _no(codigo: str, texto: str) -> Razon:
    return Razon(codigo=codigo, texto=texto, cumple=False)


def _fmt(d: Dinero) -> str:
    entero, centavos = divmod(d.centavos, 100)
    prefijo = "US$" if d.moneda == "USD" else f"{d.moneda} "
    return f"{prefijo}{entero:,}".replace(",", ".") + f",{centavos:02d}"
