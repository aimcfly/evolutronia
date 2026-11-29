"""Modo demostración: reiniciar la demo con el mes de ejemplo.

Solo existe con EVOLUTRONIA_DEMO=1 y una clave en EVOLUTRONIA_DEMO_TOKEN; se llama
con el encabezado `X-Demo-Token`. Sin clave configurada responde 404, así nadie
puede borrarle la sesión a un jurado desde la versión pública.
"""

import hmac
import os

from fastapi import APIRouter, Header, HTTPException, Request

router = APIRouter(prefix="/api/demo", tags=["demo"])


def modo_demo() -> bool:
    return os.environ.get("EVOLUTRONIA_DEMO", "").strip() == "1"


@router.post("/reiniciar")
def reiniciar(request: Request, x_demo_token: str = Header(default="")) -> dict:
    esperado = os.environ.get("EVOLUTRONIA_DEMO_TOKEN", "").strip()
    if not modo_demo() or not esperado:
        raise HTTPException(status_code=404)
    if not hmac.compare_digest(x_demo_token.strip(), esperado):
        raise HTTPException(status_code=403)
    # Import aquí para no crear un ciclo con app.py.
    from evolutronia.adapters.inbound.http.app import crear_app

    nueva = crear_app()
    request.app.state._state.clear()  # noqa: SLF001 — reemplaza el estado completo de la app
    request.app.state._state.update(nueva.state._state)  # noqa: SLF001
    return {"estado": "reiniciada", "agente_id": request.app.state.demo.agente_id}
