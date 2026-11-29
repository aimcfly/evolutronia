"""Botón de pánico: congelar o liberar al agente (Belo pidió «congelar ante un cobro raro»).

Congelado, el motor rechaza toda compra antes de evaluar nada (`domain/decidir.py`).
"""

from dataclasses import replace

from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/agentes", tags=["controles"])


def _cambiar(request: Request, agente_id: str, congelado: bool) -> dict:
    servicio = request.app.state.agent_service
    agente = servicio.get(agente_id)  # 404 si no existe (AgentError)
    servicio.update_rules(agente_id, replace(agente.reglas, congelado=congelado))
    return {"agente_id": agente_id, "congelado": congelado}


@router.post("/{agente_id}/congelar")
def congelar(agente_id: str, request: Request) -> dict:
    return _cambiar(request, agente_id, True)


@router.post("/{agente_id}/descongelar")
def descongelar(agente_id: str, request: Request) -> dict:
    return _cambiar(request, agente_id, False)
