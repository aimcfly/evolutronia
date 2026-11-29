from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from evolutronia.adapters.outbound.sqlite.models import (
    CuentaAgenteORM,
    MovimientoORM,
    OperacionORM,
    PlanRepartoORM,
    SituacionFinancieraORM,
)
from evolutronia.domain.models import (
    CuentaAgente,
    Dinero,
    EstadoOperacion,
    HistorialCompras,
    Movimiento,
    Operacion,
    PlanReparto,
    ReglaReparto,
    Reglas,
    SituacionFinanciera,
    TipoAporte,
    TipoOperacion,
)

SessionFactory = Callable[[], Session]


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


class SQLiteRepositorioAgentes:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def obtener(self, agente_id: str) -> CuentaAgente | None:
        with self._session_factory() as session:
            row = session.get(CuentaAgenteORM, agente_id)
            if row is None:
                return None
            return self._to_domain(row)

    def listar(self) -> list[CuentaAgente]:
        with self._session_factory() as session:
            rows = session.scalars(select(CuentaAgenteORM).order_by(CuentaAgenteORM.id)).all()

            return [self._to_domain(row) for row in rows]

    @staticmethod
    def _to_domain(row: CuentaAgenteORM) -> CuentaAgente:
        tope_auto = (
            Dinero(row.tope_automatico_centavos, row.tope_automatico_moneda or row.cupo_moneda)
            if row.tope_automatico_centavos is not None
            else None
        )
        reglas = Reglas(
            tope_por_compra=Dinero(row.tope_compra_centavos, row.tope_compra_moneda),
            categorias_permitidas=CuentaAgenteORM.decode_frozenset(row.categorias_permitidas_json),
            marcas_vetadas=CuentaAgenteORM.decode_frozenset(row.marcas_vetadas_json),
            comercios_vinculados=CuentaAgenteORM.decode_frozenset(row.comercios_vinculados_json),
            umbral_coincidencia=row.umbral_coincidencia,
            automatico=row.automatico,
            congelado=row.congelado,
            tope_automatico=tope_auto,
        )
        return CuentaAgente(
            id=row.id,
            nombre=row.nombre,
            cupo_disponible=Dinero(row.cupo_centavos, row.cupo_moneda),
            reglas=reglas,
        )

    def guardar(self, agente: CuentaAgente) -> None:
        with self._session_factory() as session:
            row = session.get(CuentaAgenteORM, agente.id)
            if row is None:
                row = CuentaAgenteORM(id=agente.id)
                session.add(row)
            row.nombre = agente.nombre
            row.cupo_centavos = agente.cupo_disponible.centavos
            row.cupo_moneda = agente.cupo_disponible.moneda
            row.tope_compra_centavos = agente.reglas.tope_por_compra.centavos
            row.tope_compra_moneda = agente.reglas.tope_por_compra.moneda
            row.categorias_permitidas_json = CuentaAgenteORM.encode_list(
                agente.reglas.categorias_permitidas
            )
            row.marcas_vetadas_json = CuentaAgenteORM.encode_list(agente.reglas.marcas_vetadas)
            row.comercios_vinculados_json = CuentaAgenteORM.encode_list(
                agente.reglas.comercios_vinculados
            )
            row.umbral_coincidencia = agente.reglas.umbral_coincidencia
            row.automatico = agente.reglas.automatico
            row.congelado = agente.reglas.congelado
            if agente.reglas.tope_automatico is not None:
                row.tope_automatico_centavos = agente.reglas.tope_automatico.centavos
                row.tope_automatico_moneda = agente.reglas.tope_automatico.moneda
            else:
                row.tope_automatico_centavos = None
                row.tope_automatico_moneda = None
            session.commit()


class SQLiteRepositorioOperaciones:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    @staticmethod
    def _to_domain(row: OperacionORM) -> Operacion:
        return Operacion(
            id=row.id,
            tipo=TipoOperacion(row.tipo),
            monto=Dinero(row.monto_centavos, row.monto_moneda),
            estado=EstadoOperacion(row.estado),
            vence_en=_as_utc(row.vence_en),
            clave_idempotencia=row.clave_idempotencia,
            agente_id=row.agente_id,
            solicitud_id=row.solicitud_id,
        )

    def obtener(self, operacion_id: str) -> Operacion | None:
        with self._session_factory() as session:
            row = session.get(OperacionORM, operacion_id)
            return self._to_domain(row) if row is not None else None

    def guardar(self, operacion: Operacion) -> None:
        with self._session_factory() as session:
            row = session.get(OperacionORM, operacion.id)
            if row is None:
                row = OperacionORM(id=operacion.id)
                session.add(row)
            row.tipo = operacion.tipo.value
            row.monto_centavos = operacion.monto.centavos
            row.monto_moneda = operacion.monto.moneda
            row.estado = operacion.estado.value
            row.vence_en = _as_utc(operacion.vence_en).replace(tzinfo=None)
            row.clave_idempotencia = operacion.clave_idempotencia
            row.agente_id = operacion.agente_id
            row.solicitud_id = operacion.solicitud_id
            session.commit()

    def pendientes(self) -> list[Operacion]:
        with self._session_factory() as session:
            stmt = select(OperacionORM).where(
                OperacionORM.estado == EstadoOperacion.PENDIENTE.value
            )
            rows = session.scalars(stmt).all()
            return [self._to_domain(r) for r in rows]


class SQLiteRepositorioMovimientos:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    @staticmethod
    def _to_domain(row: MovimientoORM) -> Movimiento:
        return Movimiento(
            id=row.id,
            operacion_id=row.operacion_id,
            tipo=TipoOperacion(row.tipo),
            monto=Dinero(row.monto_centavos, row.monto_moneda),
            fecha=_as_utc(row.fecha),
            explicacion=row.explicacion,
            agente_id=row.agente_id,
        )

    def agregar(self, movimiento: Movimiento) -> None:
        with self._session_factory() as session:
            if session.get(MovimientoORM, movimiento.id) is not None:
                return
            row = MovimientoORM(
                id=movimiento.id,
                operacion_id=movimiento.operacion_id,
                tipo=movimiento.tipo.value,
                monto_centavos=movimiento.monto.centavos,
                monto_moneda=movimiento.monto.moneda,
                fecha=_as_utc(movimiento.fecha).replace(tzinfo=None),
                explicacion=movimiento.explicacion,
                agente_id=movimiento.agente_id,
            )
            session.add(row)
            session.commit()

    def listar(self) -> list[Movimiento]:
        with self._session_factory() as session:
            stmt = select(MovimientoORM).order_by(MovimientoORM.fecha.asc())
            rows = session.scalars(stmt).all()
            return [self._to_domain(r) for r in rows]

    def historial_compras(self, agente_id: str) -> HistorialCompras:
        with self._session_factory() as session:
            stmt = select(MovimientoORM).where(
                MovimientoORM.agente_id == agente_id,
                MovimientoORM.tipo == TipoOperacion.COMPRA.value,
            )
            session.scalars(stmt).all()
            return HistorialCompras(
                compras_por_marca={},
                precio_habitual_por_categoria={},
            )


class SQLiteRepositorioFinanzas:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def plan(self) -> PlanReparto:
        with self._session_factory() as session:
            row = session.scalars(select(PlanRepartoORM).order_by(PlanRepartoORM.id.desc())).first()
            if row is None:
                return PlanReparto(reglas=())
            raw_rules = json.loads(row.reglas_json or "[]")
            reglas = tuple(
                ReglaReparto(
                    alcancia=item["alcancia"],
                    tipo=TipoAporte(item["tipo"]),
                    valor=int(item["valor"]),
                    moneda=item.get("moneda"),
                )
                for item in raw_rules
            )
            return PlanReparto(reglas=reglas)

    def guardar_plan(self, plan: PlanReparto) -> None:
        with self._session_factory() as session:
            payload = [
                {
                    "alcancia": r.alcancia,
                    "tipo": r.tipo.value,
                    "valor": r.valor,
                    "moneda": r.moneda,
                }
                for r in plan.reglas
            ]
            row = PlanRepartoORM(reglas_json=json.dumps(payload, ensure_ascii=False))
            session.add(row)
            session.commit()

    def situacion_del_mes(self) -> SituacionFinanciera:
        with self._session_factory() as session:
            row = session.scalars(
                select(SituacionFinancieraORM).order_by(SituacionFinancieraORM.id.desc())
            ).first()
            if row is None:
                return SituacionFinanciera(
                    ingresos_del_mes=Dinero(0, "USD"),
                    obligaciones_reservadas=Dinero(0, "USD"),
                    gastado_en_el_mes=Dinero(0, "USD"),
                )
            return SituacionFinanciera(
                ingresos_del_mes=Dinero(row.ingresos_centavos, row.ingresos_moneda),
                obligaciones_reservadas=Dinero(row.obligaciones_centavos, row.obligaciones_moneda),
                gastado_en_el_mes=Dinero(row.gastado_centavos, row.gastado_moneda),
            )
