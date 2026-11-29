from json import loads
from secrets import token_bytes

import pytest

from evolutronia.adapters.outbound.belo.cobros import (
    SimulatedBeloPayments,
)
from evolutronia.domain.models import Dinero


@pytest.fixture
def payments():
    return SimulatedBeloPayments(token_bytes(32))


def test_create_payment_link(payments):
    link = payments.crear_link("order-001", Dinero(5000))

    assert link.order_id == "order-001"
    assert link.amount == Dinero(5000)


def test_link_idempotency(payments):
    first = payments.crear_link("order-001", Dinero(5000))
    second = payments.crear_link("order-001", Dinero(5000))

    assert first == second


def test_order_conflict(payments):
    payments.crear_link("order-001", Dinero(5000))

    with pytest.raises(ValueError):
        payments.crear_link("order-001", Dinero(6000))


def test_signed_webhook(payments):
    link = payments.crear_link("order-001", Dinero(5000))
    webhook = payments.pagar_link(link.id)

    assert payments.verificar_firma(
        webhook.body,
        webhook.signature,
    )


def test_webhook_payload(payments):
    link = payments.crear_link("order-001", Dinero(5000))
    webhook = payments.pagar_link(link.id)
    payload = loads(webhook.body)

    assert payload["event"] == "payment.confirmed"
    assert payload["order_id"] == "order-001"
    assert payload["amount"] == 5000
    assert payload["link_id"] == link.id


def test_modified_webhook(payments):
    link = payments.crear_link("order-001", Dinero(5000))
    webhook = payments.pagar_link(link.id)

    assert not payments.verificar_firma(
        webhook.body + b"modified",
        webhook.signature,
    )


def test_payment_idempotency(payments):
    link = payments.crear_link("order-001", Dinero(5000))

    assert payments.pagar_link(link.id) == payments.pagar_link(link.id)


def test_unknown_link(payments):
    with pytest.raises(ValueError):
        payments.pagar_link("unknown")


@pytest.mark.parametrize("amount", [0, -100])
def test_invalid_amount(payments, amount):
    with pytest.raises(ValueError):
        payments.crear_link("order-001", Dinero(amount))


@pytest.mark.parametrize("signature", ["invalid", "a" * 64, "ñ" * 64])
def test_invalid_signature(payments, signature):
    link = payments.crear_link("order-001", Dinero(5000))
    webhook = payments.pagar_link(link.id)

    assert not payments.verificar_firma(
        webhook.body,
        signature,
    )


def test_invalid_secret():
    with pytest.raises(ValueError):
        SimulatedBeloPayments(b"short")
