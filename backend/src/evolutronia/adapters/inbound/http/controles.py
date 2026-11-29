"""Botón de pánico para congelar o liberar al agente."""

from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/agentes", tags=["controles"])


def _cambiar(
    request: Request,
    agente_id: str,
    congelado: bool,
) -> dict:
    servicio = request.app.state.agent_service
    agente = servicio.set_frozen(agente_id, congelado)

    return {
        "agente_id": agente.id,
        "congelado": agente.reglas.congelado,
    }


@router.post("/{agente_id}/congelar")
def congelar(agente_id: str, request: Request) -> dict:
    return _cambiar(request, agente_id, True)


@router.post("/{agente_id}/descongelar")
def descongelar(agente_id: str, request: Request) -> dict:
    return _cambiar(request, agente_id, False)
