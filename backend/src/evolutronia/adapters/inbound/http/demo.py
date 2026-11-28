"""Modo demostración: reiniciar la demo con el mes de ejemplo.

Solo existe con EVOLUTRONIA_DEMO=1 (en otro caso, 404). Reinicia todo el estado
en memoria y vuelve a sembrar el mes, para que cada jurado empiece igual.
"""

import os

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/api/demo", tags=["demo"])


def modo_demo() -> bool:
    return os.environ.get("EVOLUTRONIA_DEMO", "").strip() == "1"


@router.post("/reiniciar")
def reiniciar(request: Request) -> dict:
    if not modo_demo():
        raise HTTPException(status_code=404)
    # Import aquí para no crear un ciclo con app.py.
    from evolutronia.adapters.inbound.http.app import crear_app

    nueva = crear_app()
    request.app.state._state.clear()  # noqa: SLF001 — reemplaza el estado completo de la app
    request.app.state._state.update(nueva.state._state)  # noqa: SLF001
    return {"estado": "reiniciada", "agente_id": request.app.state.demo.agente_id}
