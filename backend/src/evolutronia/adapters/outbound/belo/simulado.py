
from datetime import UTC, datetime
from threading import RLock
from uuid import uuid4

from evolutronia.domain.models import (
    Dinero,
    EstadoOperacion,
    Operacion,
    TipoOperacion,
)


class SimulatedBeloGateway:
    def __init__(self, initial_balance: Dinero):
        if initial_balance.centavos < 0:
            raise ValueError("Invalid initial balance")

        self._balance = initial_balance
        self._vaults: dict[str, Dinero] = {}
        self._transfers: dict[str, tuple[str, Dinero]] = {}
        self._payments: dict[str, tuple[tuple, str]] = {}
        self._paid_operations: set[str] = set()
        self._lock = RLock()

    def saldo_principal(self) -> Dinero:
        with self._lock:
            return self._balance

    def saldo_alcancia(self, alcancia: str) -> Dinero:
        with self._lock:
            return self._vaults.get(
                alcancia,
                Dinero(0, self._balance.moneda),
            )

    def mover_a_alcancia(
        self,
        alcancia: str,
        monto: Dinero,
        clave_idempotencia: str,
    ) -> None:
        with self._lock:
            if not alcancia.strip() or not clave_idempotencia.strip():
                raise ValueError("Invalid transfer")

            fingerprint = (alcancia, monto)

            if clave_idempotencia in self._payments:
                raise ValueError("Idempotency key conflict")

            if clave_idempotencia in self._transfers:
                if self._transfers[clave_idempotencia] != fingerprint:
                    raise ValueError("Idempotency key conflict")
                return

            self._validate_amount(monto, self._balance)

            self._vaults[alcancia] = self.saldo_alcancia(alcancia) + monto
            self._balance = self._balance - monto
            self._transfers[clave_idempotencia] = fingerprint

    def convertir(self, monto: Dinero, a_moneda: str) -> Dinero:
        if monto.centavos <= 0:
            raise ValueError("Invalid amount")

        if monto.moneda == a_moneda:
            return monto

        raise NotImplementedError("Currency conversion unavailable")

    def pagar(self, operacion: Operacion) -> str:
        with self._lock:
            key = operacion.clave_idempotencia

            if not key.strip() or not operacion.id:
                raise ValueError("Invalid operation")

            if operacion.estado not in (
                EstadoOperacion.APROBADA,
                EstadoOperacion.EJECUTADA,
            ):
                raise PermissionError("Operation not approved")

            fingerprint = (
                operacion.id,
                operacion.tipo,
                operacion.agente_id,
                operacion.solicitud_id,
                operacion.monto,
            )

            if key in self._transfers:
                raise ValueError("Idempotency key conflict")

            if key in self._payments:
                previous, reference = self._payments[key]

                if previous != fingerprint:
                    raise ValueError("Idempotency key conflict")

                return reference

            if operacion.estado != EstadoOperacion.APROBADA:
                raise PermissionError("Operation not approved")

            if operacion.vence_en.tzinfo is None:
                raise ValueError("Invalid expiration timezone")

            if operacion.vence_en <= datetime.now(UTC):
                raise PermissionError("Operation expired")

            if operacion.tipo != TipoOperacion.COMPRA:
                raise ValueError("Unsupported operation")

            if operacion.id in self._paid_operations:
                raise ValueError("Operation already paid")

            if not operacion.agente_id:
                raise ValueError("Invalid agent")

            vault = f"agente:{operacion.agente_id}"
            available = self.saldo_alcancia(vault)

            self._validate_amount(operacion.monto, available)

            reference = f"sim-{uuid4().hex}"

            self._vaults[vault] = available - operacion.monto
            self._payments[key] = (fingerprint, reference)
            self._paid_operations.add(operacion.id)

            return reference

    @staticmethod
    def _validate_amount(amount: Dinero, available: Dinero) -> None:
        if amount.centavos <= 0:
            raise ValueError("Invalid amount")

        if amount.moneda != available.moneda:
            raise ValueError("Currency mismatch")

        if amount.centavos > available.centavos:
            raise ValueError("Insufficient funds")

