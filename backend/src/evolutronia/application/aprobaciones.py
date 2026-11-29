from contextlib import AbstractContextManager
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from hmac import compare_digest
from secrets import randbelow
from threading import RLock

from evolutronia.application.ports import (
    BeloGateway,
    Catalogo,
    RepositorioAgentes,
    RepositorioFinanzas,
    RepositorioMovimientos,
    RepositorioOperaciones,
)
from evolutronia.domain.decidir import decidir
from evolutronia.domain.models import (
    Decision,
    EstadoOperacion,
    Movimiento,
    Operacion,
    Producto,
    Reglas,
    SolicitudCompra,
    TipoOperacion,
    Veredicto,
)


class ApprovalError(Exception):
    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass
class ApprovalChallenge:
    operation: Operacion
    request: SolicitudCompra
    product: Producto
    rules: Reglas
    warnings: frozenset[str]
    code: str
    attempts: int = 0


class ApprovalService:
    def __init__(
        self,
        belo: BeloGateway,
        agents: RepositorioAgentes,
        catalog: Catalogo,
        operations: RepositorioOperaciones,
        movements: RepositorioMovimientos,
        finances: RepositorioFinanzas,
        demo_mode: bool = False,
        *,
        transaction_lock: AbstractContextManager[object] | None = None,
    ):
        self._belo = belo
        self._agents = agents
        self._catalog = catalog
        self._operations = operations
        self._movements = movements
        self._finances = finances
        self._demo_mode = demo_mode
        self._challenges: dict[str, ApprovalChallenge] = {}
        self._receipts: dict[str, Movimiento] = {}
        self._lock = transaction_lock if transaction_lock is not None else RLock()

    def register(
        self,
        operation: Operacion,
        request: SolicitudCompra,
        decision: Decision,
        rules: Reglas,
    ) -> None:
        with self._lock:
            if operation.id in self._challenges:
                return

            if (
                operation.tipo != TipoOperacion.COMPRA
                or operation.estado != EstadoOperacion.PENDIENTE
                or decision.veredicto != Veredicto.PEDIR_APROBACION
                or decision.elegido is None
                or operation.agente_id != request.agente_id
                or operation.solicitud_id != request.id
                or operation.monto != decision.elegido.producto.precio
                or operation.monto.centavos <= 0
            ):
                raise ValueError("Invalid approval operation")

            now = datetime.now(UTC)

            if (
                operation.vence_en.tzinfo is None
                or operation.vence_en <= now
                or operation.vence_en > now + timedelta(minutes=15)
            ):
                raise ValueError("Invalid expiration")

            if self._operations.obtener(operation.id) != operation:
                raise ValueError("Operation not registered")

            self._challenges[operation.id] = ApprovalChallenge(
                operation=operation,
                request=deepcopy(request),
                product=deepcopy(decision.elegido.producto),
                rules=rules,
                warnings=self._financial_warnings(decision),
                code=f"{randbelow(1000000):06d}",
            )

    def approve(self, operation_id: str, code: str) -> Movimiento:
        with self._lock:
            operation, challenge = self._get(operation_id)

            receipt = self._receipts.get(operation_id)

            if receipt is not None:
                self._verify_code(challenge, code)
                self._complete(operation, receipt)
                return receipt

            operation = self._expire(operation)
            self._require_pending(operation)
            self._verify_code(challenge, code)
            self._revalidate(operation, challenge)

            approved = replace(
                operation,
                estado=EstadoOperacion.APROBADA,
            )

            try:
                self._belo.pagar(approved)
            except ValueError as exc:
                raise ApprovalError(
                    "PAGO_RECHAZADO",
                    "No se pudo ejecutar el pago.",
                    409,
                ) from exc
            except PermissionError as exc:
                raise ApprovalError(
                    "OPERACION_VENCIDA",
                    "La operación ya no está autorizada.",
                    410,
                ) from exc

            movement = Movimiento(
                id=f"movement:{operation.id}",
                operacion_id=operation.id,
                tipo=operation.tipo,
                monto=operation.monto,
                fecha=datetime.now(UTC),
                explicacion=(
                    f"Compra aprobada de {challenge.product.titulo}. "
                    f"Se pagaron {operation.monto.moneda} "
                    f"{operation.monto.centavos // 100}."
                    f"{operation.monto.centavos % 100:02d}."
                ),
                agente_id=operation.agente_id,
            )

            self._receipts[operation_id] = movement
            self._complete(operation, movement)

            return movement

    def reject(self, operation_id: str) -> Operacion:
        with self._lock:
            operation, _ = self._get(operation_id)

            if operation_id in self._receipts:
                raise ApprovalError(
                    "OPERACION_EJECUTADA",
                    "El pago ya fue ejecutado.",
                    409,
                )

            operation = self._expire(operation)

            if operation.estado == EstadoOperacion.RECHAZADA:
                return operation

            self._require_pending(operation)

            rejected = replace(
                operation,
                estado=EstadoOperacion.RECHAZADA,
            )

            self._operations.guardar(rejected)

            return rejected

    def operations(
        self,
        status: EstadoOperacion | None = None,
    ) -> list[Operacion]:
        with self._lock:
            result = []

            for operation_id in self._challenges:
                operation, _ = self._get(operation_id)
                operation = self._expire(operation)

                if status is None or operation.estado == status:
                    result.append(operation)

            return result

    def history(
        self,
        agent_id: str | None = None,
    ) -> list[Movimiento]:
        with self._lock:
            return [
                movement
                for movement in self._movements.listar()
                if agent_id is None or movement.agente_id == agent_id
            ]

    def public_operation(self, operation: Operacion) -> dict:
        with self._lock:
            challenge = self._challenges[operation.id]

            code = None

            if (
                self._demo_mode
                and operation.estado == EstadoOperacion.PENDIENTE
                and operation.vence_en > datetime.now(UTC)
                and challenge.attempts < 5
            ):
                code = challenge.code

            return {
                "id": operation.id,
                "tipo": operation.tipo,
                "monto": operation.monto,
                "estado": operation.estado,
                "vence_en": operation.vence_en,
                "agente_id": operation.agente_id,
                "solicitud_id": operation.solicitud_id,
                "resumen": f"Comprar {challenge.product.titulo}",
                "codigo_demo": code,
            }

    def _get(
        self,
        operation_id: str,
    ) -> tuple[Operacion, ApprovalChallenge]:
        operation = self._operations.obtener(operation_id)
        challenge = self._challenges.get(operation_id)

        if operation is None or challenge is None:
            raise ApprovalError(
                "OPERACION_NO_ENCONTRADA",
                "La operación no existe.",
                404,
            )

        original = challenge.operation

        if replace(operation, estado=original.estado) != original:
            raise ApprovalError(
                "OPERACION_MODIFICADA",
                "La operación fue modificada.",
                409,
            )

        return operation, challenge

    def _expire(self, operation: Operacion) -> Operacion:
        if (
            operation.estado == EstadoOperacion.PENDIENTE
            and operation.vence_en <= datetime.now(UTC)
            and operation.id not in self._receipts
        ):
            operation = replace(
                operation,
                estado=EstadoOperacion.VENCIDA,
            )
            self._operations.guardar(operation)

        return operation

    @staticmethod
    def _require_pending(operation: Operacion) -> None:
        if operation.estado == EstadoOperacion.VENCIDA:
            raise ApprovalError(
                "OPERACION_VENCIDA",
                "El código de aprobación venció.",
                410,
            )

        if operation.estado != EstadoOperacion.PENDIENTE:
            raise ApprovalError(
                "OPERACION_NO_PENDIENTE",
                "La operación ya fue procesada.",
                409,
            )

    @staticmethod
    def _verify_code(
        challenge: ApprovalChallenge,
        code: str,
    ) -> None:
        if challenge.attempts >= 5:
            raise ApprovalError(
                "INTENTOS_AGOTADOS",
                "Se agotaron los intentos de aprobación.",
                403,
            )

        valid = (
            len(code) == 6
            and code.isascii()
            and code.isdigit()
            and compare_digest(challenge.code, code)
        )

        if not valid:
            challenge.attempts += 1

            raise ApprovalError(
                "CODIGO_INVALIDO",
                "El código no es correcto.",
                403,
            )

    def _revalidate(
        self,
        operation: Operacion,
        challenge: ApprovalChallenge,
    ) -> None:
        agent = self._agents.obtener(challenge.request.agente_id)

        if agent is None or agent.reglas != challenge.rules:
            raise ApprovalError(
                "REGLAS_CAMBIARON",
                "Las reglas del agente cambiaron.",
                409,
            )

        balance = self._belo.saldo_alcancia(f"agente:{agent.id}")

        if balance.moneda != operation.monto.moneda or balance.centavos < operation.monto.centavos:
            raise ApprovalError(
                "CUPO_INSUFICIENTE",
                "El cupo disponible no alcanza.",
                409,
            )

        products = [
            product
            for product in self._catalog.buscar(challenge.request)
            if product.id == challenge.product.id
        ]

        if len(products) != 1 or products[0] != challenge.product:
            raise ApprovalError(
                "PRODUCTO_CAMBIO",
                "El producto o su precio cambió.",
                409,
            )

        agent = replace(agent, cupo_disponible=balance)

        decision = decidir(
            challenge.request,
            products,
            agent,
            self._movements.historial_compras(agent.id),
            self._finances.situacion_del_mes(),
        )

        if decision.veredicto == Veredicto.RECHAZAR:
            raise ApprovalError(
                "REGLAS_CAMBIARON",
                "La compra ya no cumple las condiciones.",
                409,
            )

        if self._financial_warnings(decision) - challenge.warnings:
            raise ApprovalError(
                "SITUACION_FINANCIERA_CAMBIO",
                "La situación financiera cambió.",
                409,
            )

    @staticmethod
    def _financial_warnings(decision: Decision) -> frozenset[str]:
        return frozenset(
            reason.codigo
            for reason in decision.razones
            if reason.codigo
            in {
                "COMPROMETE_OBLIGACIONES",
                "GASTO_INUSUAL",
            }
        )

    def _complete(
        self,
        operation: Operacion,
        movement: Movimiento,
    ) -> None:
        if not any(item.id == movement.id for item in self._movements.listar()):
            self._movements.agregar(movement)

        self._operations.guardar(
            replace(
                operation,
                estado=EstadoOperacion.EJECUTADA,
            )
        )
