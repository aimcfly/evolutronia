from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from threading import RLock
from uuid import uuid4

from evolutronia.application.ports import (
    BeloGateway,
    Catalogo,
    Explicador,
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
    Razon,
    SolicitudCompra,
    TipoOperacion,
    Veredicto,
)


class PurchaseError(Exception):
    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass(frozen=True)
class PurchaseResult:
    solicitud: SolicitudCompra
    decision: Decision
    explicacion: str
    operacion: Operacion | None = None
    movimiento: Movimiento | None = None


class PurchaseService:
    def __init__(
        self,
        belo: BeloGateway,
        agents: RepositorioAgentes,
        catalog: Catalogo,
        operations: RepositorioOperaciones,
        movements: RepositorioMovimientos,
        finances: RepositorioFinanzas,
        explainer: Explicador,
        reviewer=None,
    ):
        self._belo = belo
        self._agents = agents
        self._catalog = catalog
        self._operations = operations
        self._movements = movements
        self._finances = finances
        self._explainer = explainer
        # Revisor opcional de finalistas (Jev). Sin él, el motor decide solo por reglas.
        self._reviewer = reviewer
        self._requests: dict[str, PurchaseResult] = {}
        self._lock = RLock()

    def submit(self, request: SolicitudCompra) -> PurchaseResult:
        with self._lock:
            previous = self._requests.get(request.id)

            if previous is not None:
                if previous.solicitud != request:
                    raise PurchaseError(
                        "IDEMPOTENCIA_CONFLICTO",
                        "La solicitud ya existe con otros datos.",
                        409,
                    )
                return self._refresh_result(previous)

            agent = self._agents.obtener(request.agente_id)

            if agent is None:
                raise PurchaseError(
                    "AGENTE_NO_ENCONTRADO",
                    "El agente no existe.",
                    404,
                )

            balance = self._belo.saldo_alcancia(f"agente:{agent.id}")

            agent = replace(agent, cupo_disponible=balance)

            if (
                request.presupuesto_max.centavos <= 0
                or request.presupuesto_max.moneda != balance.moneda
            ):
                raise PurchaseError(
                    "PRESUPUESTO_INVALIDO",
                    "El presupuesto no es válido.",
                    422,
                )

            products = [
                product
                for product in self._catalog.buscar(request)
                if product.precio.centavos > 0
                and product.categoria.casefold() == request.categoria.casefold()
            ]

            history = self._movements.historial_compras(agent.id)
            finances = self._finances.situacion_del_mes()

            decision = decidir(
                request,
                products,
                agent,
                history,
                finances,
                revisar=self._reviewer,
            )

            if decision.veredicto == Veredicto.EJECUTAR:
                decision = replace(
                    decision,
                    veredicto=Veredicto.PEDIR_APROBACION,
                    razones=decision.razones
                    + (
                        Razon(
                            "EJECUCION_PENDIENTE",
                            "La compra requiere autorización.",
                            False,
                        ),
                    ),
                )

            explanation = self._explainer.explicar(
                request,
                decision,
            )

            operation = None

            if decision.veredicto == Veredicto.PEDIR_APROBACION and decision.elegido is not None:
                operation = Operacion(
                    id=uuid4().hex,
                    tipo=TipoOperacion.COMPRA,
                    monto=decision.elegido.producto.precio,
                    estado=EstadoOperacion.PENDIENTE,
                    vence_en=datetime.now(UTC) + timedelta(minutes=15),
                    clave_idempotencia=uuid4().hex,
                    agente_id=agent.id,
                    solicitud_id=request.id,
                )

                self._operations.guardar(operation)

            result = PurchaseResult(
                solicitud=request,
                decision=decision,
                explicacion=explanation,
                operacion=operation,
            )

            self._requests[request.id] = result

            return result

    def _refresh_result(self, result: PurchaseResult) -> PurchaseResult:
        if result.operacion is None:
            return result

        operation = self._operations.obtener(result.operacion.id)

        if operation is None:
            raise PurchaseError(
                "OPERACION_NO_ENCONTRADA",
                "No se encontró la operación asociada.",
                409,
            )

        if operation.estado == EstadoOperacion.PENDIENTE and operation.vence_en <= datetime.now(
            UTC
        ):
            operation = replace(
                operation,
                estado=EstadoOperacion.VENCIDA,
            )

        movement = None

        if operation.estado == EstadoOperacion.EJECUTADA:
            movement = next(
                (item for item in self._movements.listar() if item.operacion_id == operation.id),
                None,
            )

        return replace(
            result,
            operacion=operation,
            movimiento=movement,
        )

    def get(self, request_id: str) -> PurchaseResult:
        with self._lock:
            result = self._requests.get(request_id)

            if result is None:
                raise PurchaseError(
                    "SOLICITUD_NO_ENCONTRADA",
                    "La solicitud no existe.",
                    404,
                )

            return self._refresh_result(result)
