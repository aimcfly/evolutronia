"""Caso de uso de finanzas: plan de reparto, ingresos, ejecución del reparto y mapa.

- Proponer un reparto no mueve plata: crea una operación REPARTO pendiente.
- `ejecutar_reparto` la ejecuta una sola vez (la llama la aprobación) y mueve
  cada aporte a su alcancía con una clave de idempotencia por alcancía.
- Las reglas viven en `domain/reparto.py` y `domain/mapa.py`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from hmac import compare_digest
from secrets import randbelow
from threading import RLock
from uuid import uuid4

from evolutronia.application.ports import BeloGateway, RepositorioFinanzas
from evolutronia.domain.cobros import Cobro, revisar_cobro
from evolutronia.domain.ingresos import TipoIngreso, plan_segun_tipo
from evolutronia.domain.mapa import Actor, Entrada, Gasto, Mapa, mapa_de_la_plata
from evolutronia.domain.models import (
    Dinero,
    EstadoOperacion,
    Movimiento,
    Operacion,
    PlanReparto,
    PropuestaReparto,
    Razon,
    SituacionFinanciera,
    TipoOperacion,
)
from evolutronia.domain.reparto import repartir, validar_plan
from evolutronia.domain.resumen import resumir_mes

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
    alertas: tuple[Razon, ...] = ()


@dataclass(frozen=True)
class Clasificacion:
    """Tipo del ingreso y de dónde salió: la persona, el modelo o nadie."""

    tipo: TipoIngreso
    origen: str  # "persona" | "modelo" | "sin_clasificar"
    nota: str | None = None


@dataclass
class _Reparto:
    propuesta: PropuestaReparto
    operacion: Operacion
    clasificacion: Clasificacion
    ejecutado: bool = False
    iniciado: bool = False
    codigo: str | None = None
    intentos: int = 0
    aportes_registrados: set[str] = field(default_factory=set)
    movimiento: Movimiento | None = None


@dataclass
class _Mes:
    ingresos: list[Entrada] = field(default_factory=list)
    asignado: dict[str, int] = field(default_factory=dict)
    gastos: list[Gasto] = field(default_factory=list)
    cobros: list[Cobro] = field(default_factory=list)
    alertas: list[Razon] = field(default_factory=list)


Clasificador = Callable[[str], TipoIngreso]
VigiaCobros = Callable[[str], tuple[float | None, float | None]]


class FinanzasService:
    """`clasificador` y `vigia` son opcionales (Jev). Sin ellos, todo sigue por reglas."""

    def __init__(
        self,
        belo: BeloGateway,
        repositorio: RepositorioFinanzas,
        *,
        clasificador: Clasificador | None = None,
        vigia: VigiaCobros | None = None,
    ):
        self._belo = belo
        self._repo = repositorio
        self._clasificador = clasificador
        self._vigia = vigia
        self._lock = RLock()
        self._repartos: dict[str, _Reparto] = {}
        self._mes = _Mes()
        self._gastos_registrados: dict[str, tuple[Gasto, tuple[Razon, ...]]] = {}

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
                alertas=tuple(self._mes.alertas),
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

    def resumen(self) -> tuple[str, ...]:
        """El mes en frases simples (cifras del mapa, texto de plantilla)."""
        mapa = self.mapa()
        with self._lock:
            return resumir_mes(mapa, self._mes.alertas)

    # --- Escritura ---

    def reemplazar_plan(self, plan: PlanReparto) -> EstadoFinanzas:
        try:
            validar_plan(plan)
        except ValueError as error:
            raise FinanzasError("PLAN_INVALIDO", str(error), 422) from error
        with self._lock:
            self._repo.guardar_plan(plan)
        return self.estado()

    def registrar_ingreso(
        self,
        monto: Dinero,
        concepto: str,
        tipo: TipoIngreso | None = None,
        *,
        publicar: bool = False,
    ) -> tuple[PropuestaReparto, Operacion]:
        """Si la persona no dice el tipo, lo sugiere el modelo; si no hay certeza, plan completo."""
        if monto.centavos <= 0:
            raise FinanzasError("MONTO_INVALIDO", "El ingreso debe ser mayor que cero.", 422)
        moneda_cuenta = self._belo.saldo_principal().moneda
        if monto.moneda != moneda_cuenta:
            raise FinanzasError(
                "MONEDA_INVALIDA", f"La cuenta opera en {moneda_cuenta}; convierte antes.", 422
            )
        clasificacion = self._clasificar(concepto, tipo)
        with self._lock:
            plan, nota = plan_segun_tipo(self._repo.plan(), clasificacion.tipo)
            clasificacion = replace(clasificacion, nota=nota)
            try:
                propuesta = repartir(monto, plan, ya_cubierto=self._mes.asignado)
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
            self._repartos[operacion.id] = _Reparto(
                propuesta,
                operacion,
                clasificacion,
                codigo=f"{randbelow(1000000):06d}" if publicar else None,
            )
            self._mes.ingresos.append(Entrada(concepto.strip() or "Ingreso", monto))
            return propuesta, operacion

    def ejecutar_reparto(self, operacion_id: str) -> Operacion:
        """Ejecuta un reparto y permite recuperar transferencias parciales."""
        with self._lock:
            reparto = self._obtener_reparto(operacion_id)

            if reparto.ejecutado:
                return reparto.operacion

            self._actualizar_vencimiento(reparto)
            self._exigir_pendiente(reparto)

            if not reparto.iniciado:
                if any(r.iniciado and not r.ejecutado for r in self._repartos.values()):
                    raise FinanzasError(
                        "REPARTO_EN_PROCESO",
                        "Hay otro reparto pendiente de completar.",
                        409,
                    )

                plan, _ = plan_segun_tipo(
                    self._repo.plan(),
                    reparto.clasificacion.tipo,
                )

                propuesta_actual = repartir(
                    reparto.propuesta.ingreso,
                    plan,
                    ya_cubierto=self._mes.asignado,
                )

                if propuesta_actual != reparto.propuesta:
                    raise FinanzasError(
                        "REPARTO_DESACTUALIZADO",
                        "La situación cambió. Revisa el reparto.",
                        409,
                    )

                saldo = self._belo.saldo_principal()
                monto = reparto.operacion.monto

                if saldo.moneda != monto.moneda or saldo.centavos < monto.centavos:
                    raise FinanzasError(
                        "SALDO_INSUFICIENTE",
                        "El saldo disponible no alcanza para el reparto.",
                        409,
                    )

                reparto.iniciado = True

            clave = reparto.operacion.clave_idempotencia

            for aporte in reparto.propuesta.aportes:
                if aporte.asignado.centavos <= 0 or aporte.alcancia in reparto.aportes_registrados:
                    continue

                try:
                    self._belo.mover_a_alcancia(
                        aporte.alcancia,
                        aporte.asignado,
                        f"{clave}:{aporte.alcancia}",
                    )
                except ValueError as error:
                    raise FinanzasError(
                        "TRANSFERENCIA_RECHAZADA",
                        "No se pudo completar el reparto.",
                        409,
                    ) from error

                self._mes.asignado[aporte.alcancia] = (
                    self._mes.asignado.get(aporte.alcancia, 0) + aporte.asignado.centavos
                )

                reparto.aportes_registrados.add(aporte.alcancia)

            reparto.ejecutado = True
            reparto.operacion = replace(
                reparto.operacion,
                estado=EstadoOperacion.EJECUTADA,
            )

            return reparto.operacion

    def _obtener_reparto(self, operacion_id: str) -> _Reparto:
        reparto = self._repartos.get(operacion_id)

        if reparto is None:
            raise FinanzasError(
                "OPERACION_NO_ENCONTRADA",
                "La operación no existe.",
                404,
            )

        return reparto

    @staticmethod
    def _actualizar_vencimiento(reparto: _Reparto) -> None:
        if (
            not reparto.iniciado
            and reparto.operacion.estado == EstadoOperacion.PENDIENTE
            and reparto.operacion.vence_en <= datetime.now(UTC)
        ):
            reparto.operacion = replace(
                reparto.operacion,
                estado=EstadoOperacion.VENCIDA,
            )

    @staticmethod
    def _exigir_pendiente(reparto: _Reparto) -> None:
        if reparto.operacion.estado == EstadoOperacion.VENCIDA:
            raise FinanzasError(
                "OPERACION_VENCIDA",
                "La propuesta venció.",
                410,
            )

        if reparto.operacion.estado != EstadoOperacion.PENDIENTE:
            raise FinanzasError(
                "OPERACION_NO_PENDIENTE",
                "La operación ya fue procesada.",
                409,
            )

    def es_reparto_publico(self, operacion_id: str) -> bool:
        with self._lock:
            reparto = self._repartos.get(operacion_id)
            return reparto is not None and reparto.codigo is not None

    def operaciones_reparto(
        self,
        estado: EstadoOperacion | None = None,
    ) -> list[Operacion]:
        with self._lock:
            operaciones = []

            for reparto in self._repartos.values():
                if reparto.codigo is None:
                    continue

                self._actualizar_vencimiento(reparto)

                if estado is None or reparto.operacion.estado == estado:
                    operaciones.append(reparto.operacion)

            return operaciones

    def reparto_publico(self, operacion_id: str, demo_mode: bool) -> dict:
        with self._lock:
            reparto = self._obtener_reparto(operacion_id)
            self._actualizar_vencimiento(reparto)
            operacion = reparto.operacion

            visible = (
                demo_mode
                and operacion.estado == EstadoOperacion.PENDIENTE
                and (reparto.iniciado or reparto.intentos < 5)
            )

            return {
                "id": operacion.id,
                "tipo": operacion.tipo,
                "monto": operacion.monto,
                "estado": operacion.estado,
                "vence_en": operacion.vence_en,
                "agente_id": None,
                "solicitud_id": None,
                "resumen": "Repartir ingreso entre alcancías",
                "codigo_demo": reparto.codigo if visible else None,
            }

    def aprobar_reparto(self, operacion_id: str, codigo: str) -> Movimiento:
        with self._lock:
            reparto = self._obtener_reparto(operacion_id)
            self._actualizar_vencimiento(reparto)

            if not reparto.ejecutado:
                self._exigir_pendiente(reparto)

            if not reparto.iniciado and reparto.intentos >= 5:
                raise FinanzasError(
                    "INTENTOS_AGOTADOS",
                    "Se agotaron los intentos de aprobación.",
                    403,
                )

            valido = (
                reparto.codigo is not None
                and len(codigo) == 6
                and codigo.isascii()
                and codigo.isdigit()
                and compare_digest(reparto.codigo, codigo)
            )

            if not valido:
                reparto.intentos += 1
                raise FinanzasError(
                    "CODIGO_INVALIDO",
                    "El código no es correcto.",
                    403,
                )

            if reparto.movimiento is not None:
                return reparto.movimiento

            operacion = self.ejecutar_reparto(operacion_id)

            reparto.movimiento = Movimiento(
                id=f"movement:{operacion.id}",
                operacion_id=operacion.id,
                tipo=TipoOperacion.REPARTO,
                monto=operacion.monto,
                fecha=datetime.now(UTC),
                explicacion="Reparto aprobado y transferido a las alcancías.",
            )

            return reparto.movimiento

    def rechazar_reparto(self, operacion_id: str) -> Operacion:
        with self._lock:
            reparto = self._obtener_reparto(operacion_id)
            self._actualizar_vencimiento(reparto)

            if reparto.iniciado:
                raise FinanzasError(
                    "OPERACION_EN_PROCESO",
                    "El reparto ya comenzó y debe completarse.",
                    409,
                )

            if reparto.operacion.estado == EstadoOperacion.RECHAZADA:
                return reparto.operacion

            self._exigir_pendiente(reparto)

            reparto.operacion = replace(
                reparto.operacion,
                estado=EstadoOperacion.RECHAZADA,
            )

            return reparto.operacion

    def registrar_gasto(
        self,
        alcancia: str,
        destino: str,
        monto: Dinero,
        actor: Actor,
        *,
        operacion_id: str | None = None,
    ) -> tuple[Razon, ...]:
        """Registra un gasto sin duplicarlo al reintentar la operación."""
        gasto = Gasto(alcancia, destino, monto, actor)

        with self._lock:
            if operacion_id is not None:
                previous = self._gastos_registrados.get(operacion_id)

                if previous is not None:
                    previous_gasto, previous_alertas = previous

                    if previous_gasto != gasto:
                        raise FinanzasError(
                            "IDEMPOTENCIA_CONFLICTO",
                            "La operación ya tiene otro gasto asociado.",
                            409,
                        )

                    return previous_alertas

            suscripcion, sospechoso = self._senales(destino)

            cobro = Cobro(
                destino,
                monto,
                dia=datetime.now(UTC).day,
            )

            alertas = revisar_cobro(
                cobro,
                self._mes.cobros,
                suscripcion=suscripcion,
                sospechoso=sospechoso,
            )

            self._mes.gastos.append(gasto)
            self._mes.cobros.append(cobro)
            self._mes.alertas.extend(alertas)

            if operacion_id is not None:
                self._gastos_registrados[operacion_id] = (
                    gasto,
                    alertas,
                )

            return alertas

    def clasificacion(self, operacion_id: str) -> Clasificacion | None:
        with self._lock:
            reparto = self._repartos.get(operacion_id)
            return reparto.clasificacion if reparto else None

    def propuesta(self, operacion_id: str) -> PropuestaReparto | None:
        with self._lock:
            reparto = self._repartos.get(operacion_id)
            return reparto.propuesta if reparto else None

    # --- Interno ---

    def _clasificar(self, concepto: str, tipo: TipoIngreso | None) -> Clasificacion:
        if tipo is not None and tipo != TipoIngreso.SIN_CLASIFICAR:
            return Clasificacion(tipo, "persona")
        if self._clasificador is None:
            return Clasificacion(TipoIngreso.SIN_CLASIFICAR, "sin_clasificar")
        try:
            sugerido = self._clasificador(concepto)
        except Exception:  # noqa: BLE001 — el modelo nunca rompe el registro de un ingreso
            sugerido = TipoIngreso.SIN_CLASIFICAR
        if sugerido == TipoIngreso.SIN_CLASIFICAR:
            return Clasificacion(sugerido, "sin_clasificar")
        return Clasificacion(sugerido, "modelo")

    def _senales(self, concepto: str) -> tuple[float | None, float | None]:
        if self._vigia is None:
            return None, None
        try:
            return self._vigia(concepto)
        except Exception:  # noqa: BLE001 — sin señales del modelo, quedan las de código
            return None, None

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
