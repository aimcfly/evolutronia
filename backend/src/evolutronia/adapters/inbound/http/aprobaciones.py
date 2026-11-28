from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from evolutronia.application.aprobaciones import (
    ApprovalError,
    ApprovalService,
)
from evolutronia.domain.models import EstadoOperacion

router = APIRouter(prefix="/api", tags=["aprobaciones"])


class ApprovalInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(max_length=32)


def service(request: Request) -> ApprovalService:
    return request.app.state.approval_service


def error_response(error: ApprovalError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status,
        content={
            "error": {
                "codigo": error.code,
                "mensaje": error.message,
            }
        },
    )


@router.get("/operaciones")
def list_operations(
    request: Request,
    estado: EstadoOperacion | None = None,
):
    approvals = service(request)

    return [approvals.public_operation(operation) for operation in approvals.operations(estado)]


@router.post("/operaciones/{operacionId}/aprobar")
def approve_operation(
    request: Request,
    operacionId: str,
    body: ApprovalInput,
):
    try:
        return service(request).approve(
            operacionId,
            body.codigo,
        )
    except ApprovalError as exc:
        return error_response(exc)


@router.post("/operaciones/{operacionId}/rechazar")
def reject_operation(
    request: Request,
    operacionId: str,
):
    approvals = service(request)

    try:
        operation = approvals.reject(operacionId)
        return approvals.public_operation(operation)
    except ApprovalError as exc:
        return error_response(exc)


@router.get("/movimientos")
def list_movements(
    request: Request,
    agente_id: str | None = None,
):
    return service(request).history(agente_id)
