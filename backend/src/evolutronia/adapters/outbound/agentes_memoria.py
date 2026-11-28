from threading import RLock

from evolutronia.domain.models import CuentaAgente


class InMemoryAgentRepository:
    def __init__(self):
        self._agents: dict[str, CuentaAgente] = {}
        self._lock = RLock()

    def obtener(self, agente_id: str) -> CuentaAgente | None:
        with self._lock:
            return self._agents.get(agente_id)

    def guardar(self, agente: CuentaAgente) -> None:
        with self._lock:
            self._agents[agente.id] = agente

    def listar(self) -> list[CuentaAgente]:
        with self._lock:
            return list(self._agents.values())
