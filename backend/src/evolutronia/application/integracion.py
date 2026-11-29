"""Une los servicios de compras, aprobaciones y finanzas sin cambiar su lógica.

- Compra pendiente → se registra en aprobaciones (código de 15 min).
- Compra aprobada → aparece como gasto en finanzas (mapa, mes y vigilancia de cobros).
- Compras lee la situación del mes desde finanzas.
"""

from __future__ import annotations

from threading import RLock

from evolutronia.application.aprobaciones import ApprovalService
from evolutronia.application.compras import PurchaseResult, PurchaseService
from evolutronia.application.finanzas import FinanzasService
from evolutronia.application.ports import RepositorioAgentes
from evolutronia.domain.mapa import Actor
from evolutronia.domain.models import (
    Decision,
    EstadoOperacion,
    PlanReparto,
    SituacionFinanciera,
    SolicitudCompra,
    Veredicto,
)


class FinanzasComoRepositorio:
    """Puerto RepositorioFinanzas sobre el servicio de finanzas."""

    def __init__(self, finanzas: FinanzasService) -> None:
        self._finanzas = finanzas

    def plan(self) -> PlanReparto:
        return self._finanzas.estado().plan

    def guardar_plan(self, plan: PlanReparto) -> None:
        self._finanzas.reemplazar_plan(plan)

    def situacion_del_mes(self) -> SituacionFinanciera:
        return self._finanzas.situacion_del_mes()


class ExplicadorPlantilla:
    """Explicación en lenguaje simple, armada con las razones del motor (sin modelo)."""

    def explicar(self, solicitud: SolicitudCompra, decision: Decision) -> str:
        if decision.veredicto == Veredicto.RECHAZAR or decision.elegido is None:
            motivo = decision.razones[0].texto if decision.razones else "nada cumple tus reglas."
            return f"No compré nada para «{solicitud.descripcion}»: {motivo}"
        p = decision.elegido.producto
        precio = f"{p.precio.moneda} {p.precio.centavos // 100}.{p.precio.centavos % 100:02d}"
        cumple = [r.texto for r in decision.elegido.razones if r.cumple][:2]
        pendiente = [r.texto for r in decision.razones if not r.cumple][:1]
        partes = [
            f"Elegí «{p.titulo}» de {p.comercio} por {precio}, "
            f"con {decision.elegido.coincidencia} % de coincidencia."
        ]
        if cumple:
            partes.append(" ".join(cumple))
        if pendiente:
            partes.append(f"Te pido aprobación: {pendiente[0]}")
        return " ".join(partes)


class CompraConAprobacion:
    """Compras + registro en aprobaciones. Mismo contrato que PurchaseService."""

    def __init__(
        self,
        compras: PurchaseService,
        aprobaciones: ApprovalService,
        agentes: RepositorioAgentes,
    ) -> None:
        self._compras = compras
        self._aprobaciones = aprobaciones
        self._agentes = agentes
        self._lock = RLock()
        self.titulos: dict[str, str] = {}

    def submit(self, solicitud: SolicitudCompra) -> PurchaseResult:
        resultado = self._compras.submit(solicitud)
        operacion = resultado.operacion
        if (
            operacion is not None
            and operacion.estado == EstadoOperacion.PENDIENTE
            and resultado.decision.elegido is not None
        ):
            agente = self._agentes.obtener(solicitud.agente_id)
            if agente is not None:
                self._aprobaciones.register(operacion, solicitud, resultado.decision, agente.reglas)
                with self._lock:
                    self.titulos[operacion.id] = resultado.decision.elegido.producto.titulo
        return resultado

    def get(self, solicitud_id: str) -> PurchaseResult:
        return self._compras.get(solicitud_id)


class AprobacionConFinanzas:
    """Aprobaciones + la compra pagada aparece en finanzas."""

    def __init__(
        self,
        aprobaciones: ApprovalService,
        finanzas: FinanzasService,
        compras: CompraConAprobacion,
    ) -> None:
        self._aprobaciones = aprobaciones
        self._finanzas = finanzas
        self._compras = compras
        self._lock = RLock()

    def approve(self, operation_id: str, code: str):
        with self._lock:
            movimiento = self._aprobaciones.approve(
                operation_id,
                code,
            )

            if movimiento.agente_id:
                titulo = self._compras.titulos.get(
                    operation_id,
                    "Compra del agente",
                )

                self._finanzas.registrar_gasto(
                    f"agente:{movimiento.agente_id}",
                    titulo,
                    movimiento.monto,
                    Actor.AGENTE_CON_APROBACION,
                    operacion_id=operation_id,
                )

            return movimiento

    def __getattr__(self, nombre: str):
        return getattr(self._aprobaciones, nombre)
