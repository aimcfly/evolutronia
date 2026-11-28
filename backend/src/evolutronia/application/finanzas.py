"""Caso de uso de finanzas: plan de reparto, ingresos, ejecución del reparto y mapa.

- Proponer un reparto no mueve plata: crea una operación REPARTO pendiente.
- `ejecutar_reparto` la ejecuta una sola vez (la llama la aprobación) y mueve
  cada aporte a su alcancía con una clave de idempotencia por alcancía.
- Las reglas viven en `domain/reparto.py` y `domain/mapa.py`.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from threading import RLock
from uuid import uuid4

from evolutronia.application.ports import BeloGateway, RepositorioFinanzas
from evolutronia.domain.mapa import Actor, Entrada, Gasto, Mapa, mapa_de_la_plata
from evolutronia.domain.models import (
    Dinero,
    EstadoOperacion,
    Operacion,
    PlanReparto,
    PropuestaReparto,
    SituacionFinanciera,
    TipoOperacion,
)
from evolutronia.domain.reparto import repartir, validar_plan

VIGENCIA_APROBACION = timedelta(minutes=15)


class FinanzasError(Exception):
    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass(frozen=True)
class Alcancia:
    nombre: str
    saldo: Dinero


@dataclass(frozen=True)
class EstadoFinanzas:
    situacion: SituacionFinanciera
    libre: Dinero
    alcancias: tuple[Alcancia, ...]
    plan: PlanReparto


@dataclass
class _Reparto:
    propuesta: PropuestaReparto
    operacion: Operacion
    ejecutado: bool = False


@dataclass
class _Mes:
    ingresos: list[Entrada] = field(default_factory=list)
    asignado: dict[str, int] = field(default_factory=dict)
    gastos: list[Gasto] = field(default_factory=list)


class FinanzasService:
    def __init__(self, belo: BeloGateway, repositorio: RepositorioFinanzas):
        self._belo = belo
        self._repo = repositorio
        self._lock = RLock()
        self._repartos: dict[str, _Reparto] = {}
        self._mes = _Mes()

    # --- Lectura ---

    def estado(self) -> EstadoFinanzas:
        with self._lock:
            plan = self._repo.plan()
            moneda = self._belo.saldo_principal().moneda
            alcancias = tuple(
                Alcancia(r.alcancia, self._belo.saldo_alcancia(r.alcancia)) for r in plan.reglas
            )
            return EstadoFinanzas(
                situacion=self._situacion(moneda),
                libre=self._belo.saldo_principal(),
                alcancias=alcancias,
                plan=plan,
            )

    def situacion_del_mes(self) -> SituacionFinanciera:
        """Para el control financiero del motor de compras."""
        with self._lock:
            return self._situacion(self._belo.saldo_principal().moneda)

    def mapa(self) -> Mapa:
        with self._lock:
            moneda = self._belo.saldo_principal().moneda
            asignado = {k: Dinero(v, moneda) for k, v in self._mes.asignado.items()}
            return mapa_de_la_plata(self._entradas_agrupadas(), asignado, self._mes.gastos)

    # --- Escritura ---

    def reemplazar_plan(self, plan: PlanReparto) -> EstadoFinanzas:
        try:
            validar_plan(plan)
        except ValueError as error:
            raise FinanzasError("PLAN_INVALIDO", str(error), 422) from error
        with self._lock:
            self._repo.guardar_plan(plan)
        return self.estado()

    def registrar_ingreso(self, monto: Dinero, concepto: str) -> tuple[PropuestaReparto, Operacion]:
        if monto.centavos <= 0:
            raise FinanzasError("MONTO_INVALIDO", "El ingreso debe ser mayor que cero.", 422)
        with self._lock:
            try:
                propuesta = repartir(monto, self._repo.plan())
            except ValueError as error:
                raise FinanzasError("PLAN_INVALIDO", str(error), 422) from error
            operacion = Operacion(
                id=f"op-{uuid4().hex[:12]}",
                tipo=TipoOperacion.REPARTO,
                monto=Dinero(monto.centavos - propuesta.libre.centavos, monto.moneda),
                estado=EstadoOperacion.PENDIENTE,
                vence_en=datetime.now(UTC) + VIGENCIA_APROBACION,
                clave_idempotencia=uuid4().hex,
            )
            self._repartos[operacion.id] = _Reparto(propuesta, operacion)
            self._mes.ingresos.append(Entrada(concepto.strip() or "Ingreso", monto))
            return propuesta, operacion

    def ejecutar_reparto(self, operacion_id: str) -> Operacion:
        """Mueve cada aporte a su alcancía. Repetirlo no mueve nada dos veces."""
        with self._lock:
            reparto = self._repartos.get(operacion_id)
            if reparto is None:
                raise FinanzasError("OPERACION_NO_ENCONTRADA", "La operación no existe.", 404)
            if reparto.ejecutado:
                return reparto.operacion
            clave = reparto.operacion.clave_idempotencia
            for aporte in reparto.propuesta.aportes:
                if aporte.asignado.centavos > 0:
                    # La conversión a `moneda_destino` la haría Belo (simulado: misma moneda).
                    self._belo.mover_a_alcancia(
                        aporte.alcancia, aporte.asignado, f"{clave}:{aporte.alcancia}"
                    )
                    self._mes.asignado[aporte.alcancia] = (
                        self._mes.asignado.get(aporte.alcancia, 0) + aporte.asignado.centavos
                    )
            reparto.ejecutado = True
            reparto.operacion = replace(reparto.operacion, estado=EstadoOperacion.EJECUTADA)
            return reparto.operacion

    def registrar_gasto(self, alcancia: str, destino: str, monto: Dinero, actor: Actor) -> None:
        """Lo llama la compra ejecutada para que aparezca en el mapa y en el mes."""
        with self._lock:
            self._mes.gastos.append(Gasto(alcancia, destino, monto, actor))

    def propuesta(self, operacion_id: str) -> PropuestaReparto | None:
        with self._lock:
            reparto = self._repartos.get(operacion_id)
            return reparto.propuesta if reparto else None

    # --- Interno ---

    def _situacion(self, moneda: str) -> SituacionFinanciera:
        ingresos = sum(e.monto.centavos for e in self._mes.ingresos)
        obligaciones = sum(v for k, v in self._mes.asignado.items() if not k.startswith("agente:"))
        gastado = sum(g.monto.centavos for g in self._mes.gastos)
        return SituacionFinanciera(
            ingresos_del_mes=Dinero(ingresos, moneda),
            obligaciones_reservadas=Dinero(obligaciones, moneda),
            gastado_en_el_mes=Dinero(gastado, moneda),
        )

    def _entradas_agrupadas(self) -> list[Entrada]:
        por_fuente: dict[str, int] = {}
        for e in self._mes.ingresos:
            por_fuente[e.fuente] = por_fuente.get(e.fuente, 0) + e.monto.centavos
        moneda = self._belo.saldo_principal().moneda
        return [Entrada(f, Dinero(c, moneda)) for f, c in por_fuente.items()]


def explicar(propuesta: PropuestaReparto) -> str:
    partes = [a.razon.texto for a in propuesta.aportes]
    entero, centavos = divmod(propuesta.libre.centavos, 100)
    partes.append(f"Quedan libres {propuesta.libre.moneda} {entero},{centavos:02d}.")
    return " ".join(partes) + " Nada se mueve hasta que lo apruebes."
