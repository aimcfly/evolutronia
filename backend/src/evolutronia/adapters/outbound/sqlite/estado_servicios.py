"""Capture and restore the simulated application services."""

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Literal

from pydantic import TypeAdapter

from evolutronia.adapters.outbound.agentes_memoria import (
    InMemoryAgentRepository,
)
from evolutronia.adapters.outbound.memoria import (
    MovimientosEnMemoria,
    OperacionesEnMemoria,
)
from evolutronia.adapters.outbound.sqlite.estado import (
    FinanceState,
    PurchaseState,
)
from evolutronia.application.demo import MesDemo
from evolutronia.application.integracion import AprobacionConFinanzas
from evolutronia.domain.models import (
    CuentaAgente,
    Dinero,
    Movimiento,
    Operacion,
    Reglas,
)


@dataclass
class ServiceState:
    agents: dict[str, CuentaAgente]
    agent_creations: dict[str, tuple[str, Dinero, Reglas, str]]
    operations: dict[str, Operacion]
    movements: list[Movimiento]
    purchases: PurchaseState
    finances: FinanceState
    titles: dict[str, str]
    registered_purchases: set[str] = field(default_factory=set)
    demo_agent_id: str | None = None
    version: Literal[1] = 1


_adapter = TypeAdapter(ServiceState)


def encode_service_state(state: ServiceState) -> bytes:
    return _adapter.dump_json(state)


def decode_service_state(content: bytes) -> ServiceState:
    return _adapter.validate_json(content)


def _components(state):
    purchase_wrapper = state.purchase_service
    purchases = purchase_wrapper._compras
    approvals = purchase_wrapper._aprobaciones
    finance = state.finanzas
    agents = state.repositorio_agentes
    operations = purchases._operations
    movements = purchases._movements

    accounting = state.approval_service

    if not isinstance(accounting, AprobacionConFinanzas):
        accounting = accounting._compras

    if not isinstance(accounting, AprobacionConFinanzas):
        raise TypeError("Unsupported approval service")

    if not isinstance(agents, InMemoryAgentRepository):
        raise TypeError("Unsupported agent repository")

    if not isinstance(operations, OperacionesEnMemoria):
        raise TypeError("Unsupported operation repository")

    if not isinstance(movements, MovimientosEnMemoria):
        raise TypeError("Unsupported movement repository")

    return (
        purchase_wrapper,
        purchases,
        approvals,
        finance,
        agents,
        operations,
        movements,
        accounting,
    )


def capture_services(state) -> ServiceState:
    """Capture services while no requests are modifying them."""
    (
        wrapper,
        purchases,
        approvals,
        finance,
        agents,
        operations,
        movements,
        accounting,
    ) = _components(state)

    demo = getattr(state, "demo", None)

    snapshot = ServiceState(
        agents={agent.id: agent for agent in agents.listar()},
        agent_creations=state.agent_service._creations,
        operations=operations._datos,
        movements=movements.listar(),
        purchases=PurchaseState(
            requests=purchases._requests,
            challenges=approvals._challenges,
            receipts=approvals._receipts,
        ),
        finances=FinanceState(
            plan=finance._repo.plan(),
            month=finance._mes,
            distributions=finance._repartos,
            registered_expenses=getattr(
                finance,
                "_gastos_registrados",
                {},
            ),
        ),
        titles=wrapper.titulos,
        registered_purchases=getattr(
            accounting,
            "_registradas",
            set(),
        ),
        demo_agent_id=demo.agente_id if demo else None,
    )

    return deepcopy(snapshot)


def restore_services(state, snapshot: ServiceState) -> None:
    """Restore services before accepting any requests."""
    (
        wrapper,
        purchases,
        approvals,
        finance,
        agents,
        operations,
        movements,
        accounting,
    ) = _components(state)

    snapshot = deepcopy(snapshot)

    if snapshot.version != 1:
        raise ValueError("Unsupported service state version")

    if snapshot.demo_agent_id is not None and snapshot.demo_agent_id not in snapshot.agents:
        raise ValueError("Demo agent missing")

    if snapshot.finances.registered_expenses and not hasattr(finance, "_gastos_registrados"):
        raise ValueError("Unsupported financial idempotency state")

    if snapshot.registered_purchases and not hasattr(accounting, "_registradas"):
        raise ValueError("Unsupported legacy accounting state")

    finance._repo.guardar_plan(snapshot.finances.plan)

    agents._agents = snapshot.agents

    state.agent_service._creations = snapshot.agent_creations

    operations._datos = snapshot.operations
    movements._datos = snapshot.movements

    purchases._requests = snapshot.purchases.requests
    approvals._challenges = snapshot.purchases.challenges
    approvals._receipts = snapshot.purchases.receipts

    finance._mes = snapshot.finances.month
    finance._repartos = snapshot.finances.distributions

    if hasattr(finance, "_gastos_registrados"):
        finance._gastos_registrados = snapshot.finances.registered_expenses

    wrapper.titulos = snapshot.titles

    if hasattr(accounting, "_registradas"):
        accounting._registradas = snapshot.registered_purchases

    if snapshot.demo_agent_id is not None:
        state.demo = MesDemo(agente_id=snapshot.demo_agent_id)
