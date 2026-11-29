from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from evolutronia.adapters.outbound.sqlite.db import Base


class CuentaAgenteORM(Base):
    __tablename__ = "cuentas_agente"

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    cupo_centavos: Mapped[int] = mapped_column(Integer, nullable=False)
    cupo_moneda: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")

    tope_compra_centavos: Mapped[int] = mapped_column(Integer, nullable=False)
    tope_compra_moneda: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    categorias_permitidas_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    marcas_vetadas_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    comercios_vinculados_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    umbral_coincidencia: Mapped[int] = mapped_column(Integer, nullable=False, default=80)
    automatico: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    congelado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    tope_automatico_centavos: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tope_automatico_moneda: Mapped[str | None] = mapped_column(String(16), nullable=True)

    @staticmethod
    def encode_list(items) -> str:
        return json.dumps(sorted(list(items)), ensure_ascii=False)

    @staticmethod
    def decode_frozenset(raw: str) -> frozenset[str]:
        return frozenset(json.loads(raw or "[]"))


class OperacionORM(Base):
    __tablename__ = "operaciones"

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    tipo: Mapped[str] = mapped_column(String(32), nullable=False)
    monto_centavos: Mapped[int] = mapped_column(Integer, nullable=False)
    monto_moneda: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    estado: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    vence_en: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    clave_idempotencia: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    agente_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    solicitud_id: Mapped[str | None] = mapped_column(String(120), nullable=True)


class MovimientoORM(Base):
    __tablename__ = "movimientos"

    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    operacion_id: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    tipo: Mapped[str] = mapped_column(String(32), nullable=False)
    monto_centavos: Mapped[int] = mapped_column(Integer, nullable=False)
    monto_moneda: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    fecha: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    explicacion: Mapped[str] = mapped_column(Text, nullable=False)
    agente_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)


class PlanRepartoORM(Base):
    __tablename__ = "planes_reparto"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reglas_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")


class SituacionFinancieraORM(Base):
    __tablename__ = "situaciones_financieras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingresos_centavos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ingresos_moneda: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    obligaciones_centavos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    obligaciones_moneda: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    gastado_centavos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    gastado_moneda: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
