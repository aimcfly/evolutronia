from dataclasses import asdict
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Header, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from evolutronia.application.compras import (
    PurchaseError,
    PurchaseResult,
    PurchaseService,
)
from evolutronia.domain.models import Dinero, SolicitudCompra

router = APIRouter(prefix="/api", tags=["compras"])


class MoneyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    centavos: int = Field(strict=True, gt=0)
    moneda: str = Field(min_length=3, max_length=3)


class PurchaseInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    descripcion: str = Field(min_length=1, max_length=2000)
    categoria: str = Field(min_length=1, max_length=100)
    presupuesto_max: MoneyInput
    atributos: dict[str, str] = Field(default_factory=dict)
    marcas_preferidas: frozenset[str] = frozenset()


def service(request: Request) -> PurchaseService:
    return request.app.state.purchase_service


def serialize(result: PurchaseResult) -> dict:
    data = asdict(result.solicitud)
    data["decision"] = asdict(result.decision)
    data["decision"]["explicacion"] = result.explicacion
    data["operacion"] = None
    data["movimiento"] = result.movimiento

    if result.operacion is not None:
        operation = asdict(result.operacion)
        operation.pop("clave_idempotencia", None)
        operation["resumen"] = result.explicacion
        data["operacion"] = operation

    return jsonable_encoder(data)


def error_response(error: PurchaseError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status,
        content={
            "error": {
                "codigo": error.code,
                "mensaje": error.message,
            }
        },
    )


@router.post("/agentes/{agenteId}/solicitudes", status_code=201)
def create_purchase(
    request: Request,
    agenteId: str,
    body: PurchaseInput,
    key: Annotated[
        str | None,
        Header(alias="Idempotency-Key", max_length=128),
    ] = None,
):
    purchase = SolicitudCompra(
        id=f"{agenteId}:{key}" if key else uuid4().hex,
        agente_id=agenteId,
        descripcion=body.descripcion,
        categoria=body.categoria,
        presupuesto_max=Dinero(
            body.presupuesto_max.centavos,
            body.presupuesto_max.moneda,
        ),
        atributos=body.atributos,
        marcas_preferidas=body.marcas_preferidas,
    )

    try:
        return serialize(service(request).submit(purchase))
    except PurchaseError as exc:
        return error_response(exc)


@router.get("/solicitudes/{solicitudId}")
def get_purchase(request: Request, solicitudId: str):
    try:
        return serialize(service(request).get(solicitudId))
    except PurchaseError as exc:
        return error_response(exc)
