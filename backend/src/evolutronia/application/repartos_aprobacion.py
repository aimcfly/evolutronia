"""Integra los repartos con las operaciones de compra existentes."""

from evolutronia.application.finanzas import FinanzasService
from evolutronia.application.integracion import AprobacionConFinanzas
from evolutronia.application.ports import RepositorioMovimientos
from evolutronia.domain.models import (
    EstadoOperacion,
    Movimiento,
    Operacion,
    TipoOperacion,
)


class RepartosConAprobacion:
    def __init__(
        self,
        compras: AprobacionConFinanzas,
        finanzas: FinanzasService,
        movimientos: RepositorioMovimientos,
        *,
        demo_mode: bool = False,
    ) -> None:
        self._compras = compras
        self._finanzas = finanzas
        self._movimientos = movimientos
        self._demo_mode = demo_mode

    def operations(
        self,
        status: EstadoOperacion | None = None,
    ) -> list[Operacion]:
        return self._compras.operations(status) + self._finanzas.operaciones_reparto(status)

    def public_operation(self, operation: Operacion) -> dict:
        if operation.tipo == TipoOperacion.REPARTO:
            return self._finanzas.reparto_publico(
                operation.id,
                self._demo_mode,
            )

        return self._compras.public_operation(operation)

    def approve(self, operation_id: str, code: str) -> Movimiento:
        if self._finanzas.es_reparto_publico(operation_id):
            movimiento = self._finanzas.aprobar_reparto(
                operation_id,
                code,
            )

            self._movimientos.agregar(movimiento)
            return movimiento

        return self._compras.approve(operation_id, code)

    def reject(self, operation_id: str) -> Operacion:
        if self._finanzas.es_reparto_publico(operation_id):
            return self._finanzas.rechazar_reparto(operation_id)

        return self._compras.reject(operation_id)

    def __getattr__(self, nombre: str):
        return getattr(self._compras, nombre)
