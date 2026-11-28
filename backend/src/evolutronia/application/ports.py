"""Puertos: lo que el núcleo necesita del mundo exterior.

Cada puerto tiene al menos un adaptador en `adapters/outbound/`. Los casos de
uso reciben puertos, nunca adaptadores concretos; así cada persona trabaja en
su adaptador sin tocar el núcleo, y Belo puede cambiar el simulado por el real.
"""

from __future__ import annotations

from typing import Protocol

from evolutronia.domain.models import (
    Candidato,
    CuentaAgente,
    Decision,
    Dinero,
    HistorialCompras,
    Movimiento,
    Operacion,
    PlanReparto,
    Producto,
    SituacionFinanciera,
    SolicitudCompra,
)


class BeloGateway(Protocol):
    """Productos de Belo. Adaptadores: `belo/simulado.py` (MVP) y `belo/mcp.py` (extra)."""

    def saldo_principal(self) -> Dinero: ...

    def saldo_alcancia(self, alcancia: str) -> Dinero: ...

    def mover_a_alcancia(self, alcancia: str, monto: Dinero, clave_idempotencia: str) -> None:
        """Pasa plata del saldo principal a una alcancía.

        El cupo de un agente es la alcancía `agente:<id>`.
        """

    def convertir(self, monto: Dinero, a_moneda: str) -> Dinero:
        """Convierte entre monedas a la cotización de Belo (extra, no MVP)."""

    def pagar(self, operacion: Operacion) -> str:
        """Ejecuta un pago ya aprobado. Devuelve la referencia del pago.

        Debe ser idempotente por `operacion.clave_idempotencia`.
        """


class Catalogo(Protocol):
    """Comercio donde compra el agente. En el MVP, un JSON simulado."""

    def buscar(self, solicitud: SolicitudCompra) -> list[Producto]: ...


class Puntuador(Protocol):
    """Mide qué tanto cumple un producto los requisitos (0-100).

    Adaptadores: por reglas (código puro) y por modelo de decisión (Jev/Clef).
    """

    def puntuar(
        self, solicitud: SolicitudCompra, producto: Producto, historial: HistorialCompras
    ) -> Candidato: ...


class Explicador(Protocol):
    """Redacta la explicación para la persona.

    Las cifras y las razones vienen de la `Decision`; el explicador solo las
    pone en lenguaje simple. No puede inventar ni cambiar montos.
    """

    def explicar(self, solicitud: SolicitudCompra, decision: Decision) -> str: ...


class RepositorioAgentes(Protocol):
    def obtener(self, agente_id: str) -> CuentaAgente | None: ...

    def guardar(self, agente: CuentaAgente) -> None: ...

    def listar(self) -> list[CuentaAgente]: ...


class RepositorioOperaciones(Protocol):
    def obtener(self, operacion_id: str) -> Operacion | None: ...

    def guardar(self, operacion: Operacion) -> None: ...

    def pendientes(self) -> list[Operacion]: ...


class RepositorioMovimientos(Protocol):
    def agregar(self, movimiento: Movimiento) -> None: ...

    def listar(self) -> list[Movimiento]: ...

    def historial_compras(self, agente_id: str) -> HistorialCompras: ...


class RepositorioFinanzas(Protocol):
    def plan(self) -> PlanReparto: ...

    def guardar_plan(self, plan: PlanReparto) -> None: ...

    def situacion_del_mes(self) -> SituacionFinanciera: ...
