from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest, digest
from json import dumps
from threading import RLock
from uuid import uuid4

from evolutronia.domain.models import Dinero


@dataclass(frozen=True)
class PaymentLink:
    id: str
    order_id: str
    amount: Dinero


@dataclass(frozen=True)
class SignedWebhook:
    body: bytes
    signature: str


class SimulatedBeloPayments:
    def __init__(self, secret: bytes):
        if len(secret) < 32:
            raise ValueError("Invalid signing secret")

        self._secret = secret
        self._links: dict[str, PaymentLink] = {}
        self._orders: dict[str, str] = {}
        self._payments: dict[str, SignedWebhook] = {}
        self._lock = RLock()

    def crear_link(
        self,
        order_id: str,
        amount: Dinero,
    ) -> PaymentLink:
        with self._lock:
            if not order_id.strip() or amount.centavos <= 0:
                raise ValueError("Invalid payment link")

            if order_id in self._orders:
                link = self._links[self._orders[order_id]]

                if link.amount != amount:
                    raise ValueError("Order conflict")

                return link

            link = PaymentLink(
                id=uuid4().hex,
                order_id=order_id,
                amount=amount,
            )

            self._links[link.id] = link
            self._orders[order_id] = link.id

            return link

    def pagar_link(self, link_id: str) -> SignedWebhook:
        with self._lock:
            if link_id not in self._links:
                raise ValueError("Payment link not found")

            if link_id in self._payments:
                return self._payments[link_id]

            link = self._links[link_id]

            body = dumps(
                {
                    "event": "payment.confirmed",
                    "payment_id": uuid4().hex,
                    "link_id": link.id,
                    "order_id": link.order_id,
                    "amount": link.amount.centavos,
                    "currency": link.amount.moneda,
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")

            webhook = SignedWebhook(
                body=body,
                signature=self._sign(body),
            )

            self._payments[link_id] = webhook

            return webhook

    def verificar_firma(
        self,
        body: bytes,
        signature: str,
    ) -> bool:
        if len(signature) != 64 or not signature.isascii():
            return False

        return compare_digest(self._sign(body), signature)

    def _sign(self, body: bytes) -> str:
        return digest(self._secret, body, sha256).hex()
