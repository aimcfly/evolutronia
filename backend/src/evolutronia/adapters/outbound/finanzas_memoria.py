from threading import RLock

from evolutronia.domain.models import Dinero, PlanReparto, SituacionFinanciera


class InMemoryFinanzasRepository:
    """Plan de reparto en memoria (MVP). La situación del mes la calcula el servicio."""

    def __init__(self) -> None:
        self._plan = PlanReparto()
        self._lock = RLock()

    def plan(self) -> PlanReparto:
        with self._lock:
            return self._plan

    def guardar_plan(self, plan: PlanReparto) -> None:
        with self._lock:
            self._plan = plan

    def situacion_del_mes(self) -> SituacionFinanciera:
        cero = Dinero(0)
        return SituacionFinanciera(cero, cero, cero)
