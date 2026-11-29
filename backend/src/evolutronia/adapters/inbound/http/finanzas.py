"""Endpoints de finanzas (docs/contrato-api.yaml): plan, ingresos y mapa de la plata."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from evolutronia.application.finanzas import (
    Clasificacion,
    EstadoFinanzas,
    FinanzasService,
    explicar,
)
from evolutronia.domain.ingresos import TipoIngreso
from evolutronia.domain.mapa import Mapa
from evolutronia.domain.models import (
    AporteReparto,
    Dinero,
    Operacion,
    PlanReparto,
    PropuestaReparto,
    ReglaReparto,
    TipoAporte,
)

router = APIRouter(prefix="/api/finanzas", tags=["finanzas"])


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class DineroEntrada(_Entrada):
    # Tope de US$ 1.000.000 por movimiento: evita cifras absurdas en la demo compartida.
    centavos: int = Field(strict=True, gt=0, le=100_000_000)
    moneda: str = Field(min_length=3, max_length=4)

    def to_domain(self) -> Dinero:
        return Dinero(self.centavos, self.moneda)


class ReglaEntrada(_Entrada):
    alcancia: str = Field(min_length=1, max_length=60)
    tipo: Literal["FIJO", "PORCENTAJE"]
    valor: int = Field(strict=True, ge=0)
    moneda: str | None = Field(default=None, min_length=3, max_length=4)


class PlanEntrada(_Entrada):
    reglas: list[ReglaEntrada] = Field(max_length=20)

    def to_domain(self) -> PlanReparto:
        return PlanReparto(
            reglas=tuple(
                ReglaReparto(r.alcancia, TipoAporte(r.tipo), r.valor, r.moneda) for r in self.reglas
            )
        )


class IngresoEntrada(_Entrada):
    monto: DineroEntrada
    concepto: str = Field(min_length=1, max_length=120)
    tipo: (
        Literal["pago_de_cliente", "reembolso", "prestamo", "transferencia_propia", "otro"] | None
    ) = None


def servicio(request: Request) -> FinanzasService:
    return request.app.state.finanzas


@router.get("")
def obtener(request: Request) -> dict:
    return _estado(servicio(request).estado())


@router.put("/plan")
def reemplazar_plan(plan: PlanEntrada, request: Request) -> dict:
    return _estado(servicio(request).reemplazar_plan(plan.to_domain()))


@router.post("/ingresos", status_code=201)
def registrar_ingreso(ingreso: IngresoEntrada, request: Request) -> dict:
    s = servicio(request)
    tipo = TipoIngreso(ingreso.tipo) if ingreso.tipo else None
    propuesta, operacion = s.registrar_ingreso(
        ingreso.monto.to_domain(),
        ingreso.concepto,
        tipo,
        publicar=True,
    )
    return _propuesta(propuesta, operacion, s.clasificacion(operacion.id))


@router.get("/resumen")
def resumen(request: Request) -> dict:
    return {"frases": list(servicio(request).resumen())}


@router.get("/mapa")
def mapa(request: Request) -> dict:
    return _mapa(servicio(request).mapa())


# --- Traducción a JSON del contrato ---


def _dinero(d: Dinero) -> dict:
    return {"centavos": d.centavos, "moneda": d.moneda}


def _plan(plan: PlanReparto) -> dict:
    return {
        "reglas": [
            {"alcancia": r.alcancia, "tipo": r.tipo.value, "valor": r.valor, "moneda": r.moneda}
            for r in plan.reglas
        ]
    }


def _estado(e: EstadoFinanzas) -> dict:
    return {
        "ingresos_del_mes": _dinero(e.situacion.ingresos_del_mes),
        "obligaciones_reservadas": _dinero(e.situacion.obligaciones_reservadas),
        "gastado_en_el_mes": _dinero(e.situacion.gastado_en_el_mes),
        "libre": _dinero(e.libre),
        "alcancias": [{"nombre": a.nombre, "saldo": _dinero(a.saldo)} for a in e.alcancias],
        "plan": _plan(e.plan),
        "alertas": [{"codigo": a.codigo, "texto": a.texto} for a in e.alertas],
    }


def _aporte(a: AporteReparto) -> dict:
    return {
        "alcancia": a.alcancia,
        "pedido": _dinero(a.pedido),
        "asignado": _dinero(a.asignado),
        "razon": {"codigo": a.razon.codigo, "texto": a.razon.texto, "cumple": a.razon.cumple},
        "moneda_destino": a.moneda_destino,
    }


def _operacion(o: Operacion) -> dict:
    return {
        "id": o.id,
        "tipo": o.tipo.value,
        "monto": _dinero(o.monto),
        "estado": o.estado.value,
        "vence_en": o.vence_en.isoformat(),
    }


def _propuesta(p: PropuestaReparto, o: Operacion, c: Clasificacion | None) -> dict:
    explicacion = explicar(p)
    if c and c.nota:
        explicacion = f"{c.nota} {explicacion}"
    return {
        "tipo_ingreso": c.tipo.value if c else "sin_clasificar",
        "origen_tipo": c.origen if c else "sin_clasificar",
        "ingreso": _dinero(p.ingreso),
        "aportes": [_aporte(a) for a in p.aportes],
        "libre": _dinero(p.libre),
        "explicacion": explicacion,
        "operacion": _operacion(o),
    }


def _mapa(m: Mapa) -> dict:
    return {
        "total": _dinero(m.total),
        "tramos": [
            {
                "origen": t.origen,
                "destino": t.destino,
                "monto": _dinero(t.monto),
                "porcentaje": t.porcentaje,
                "actor": t.actor.value,
            }
            for t in m.tramos
        ],
    }
