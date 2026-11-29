"""Repositorios en memoria para operaciones y movimientos (MVP y demo).

Se reemplazan por los de SQLite (PR de Fernanda) sin tocar los servicios.
"""

from threading import RLock

from evolutronia.domain.models import (
    EstadoOperacion,
    HistorialCompras,
    Movimiento,
    Operacion,
)


class OperacionesEnMemoria:
    def __init__(self) -> None:
        self._datos: dict[str, Operacion] = {}
        self._lock = RLock()

    def obtener(self, operacion_id: str) -> Operacion | None:
        with self._lock:
            return self._datos.get(operacion_id)

    def guardar(self, operacion: Operacion) -> None:
        with self._lock:
            self._datos[operacion.id] = operacion

    def pendientes(self) -> list[Operacion]:
        with self._lock:
            return [o for o in self._datos.values() if o.estado == EstadoOperacion.PENDIENTE]


class MovimientosEnMemoria:
    """Solo se agregan; nunca se editan ni se borran."""

    def __init__(self) -> None:
        self._datos: list[Movimiento] = []
        self._lock = RLock()

    def agregar(self, movimiento: Movimiento) -> None:
        with self._lock:
            if all(m.id != movimiento.id for m in self._datos):
                self._datos.append(movimiento)

    def listar(self) -> list[Movimiento]:
        with self._lock:
            return list(self._datos)

    def historial_compras(self, agente_id: str) -> HistorialCompras:
        # El movimiento no guarda marca ni categoría: el MVP no usa historial para puntuar.
        return HistorialCompras()
