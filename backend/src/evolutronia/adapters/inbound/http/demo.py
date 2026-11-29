"""Modo demostración: reiniciar la demo con el mes de ejemplo.

Solo existe con EVOLUTRONIA_DEMO=1 y una clave en EVOLUTRONIA_DEMO_TOKEN; se llama
con el encabezado `X-Demo-Token`. Sin clave configurada responde 404, así nadie
puede borrarle la sesión a un jurado desde la versión pública.
"""

import hmac
import os
import threading
import time

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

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
    if not request.app.guardia_demo.iniciar_reinicio_manual():
        raise HTTPException(
            status_code=409,
            detail="La demo está ocupada. Intenta nuevamente.",
        )

    reiniciar_estado(request.app)
    return {"estado": "reiniciada", "agente_id": request.app.state.demo.agente_id}


def reiniciar_estado(app) -> None:
    """Reemplaza todo el estado en memoria por un mes de ejemplo nuevo."""
    from evolutronia.adapters.inbound.http.app import crear_app

    nueva = crear_app()
    app.state = nueva.state


# --- Protección de la demo pública (todos los visitantes comparten el estado) ---

INACTIVIDAD_SEGUNDOS = 600  # tras 10 min sin uso, el siguiente visitante encuentra la demo limpia
ESCRITURAS_POR_MINUTO = 30  # por visitante, solo POST y PUT


class GuardiaDemo:
    def __init__(self, reloj=time.monotonic) -> None:
        self._reloj = reloj
        self._lock = threading.Lock()
        self.ultimo_uso = reloj()
        self._escrituras: dict[str, list[float]] = {}
        self._activas = 0
        self._reiniciando = False

    def iniciar_peticion(self, *, reinicio_manual: bool = False) -> bool | None:
        """Admit a request and reserve exclusive access for an automatic reset."""
        with self._lock:
            if self._reiniciando:
                return None

            ahora = self._reloj()
            reiniciar = (
                not reinicio_manual
                and self._activas == 0
                and ahora - self.ultimo_uso > INACTIVIDAD_SEGUNDOS
            )

            self._activas += 1
            self.ultimo_uso = ahora

            if reiniciar:
                self._reiniciando = True

            return reiniciar

    def iniciar_reinicio_manual(self) -> bool:
        """Reserve exclusive access after validating the reset token."""
        with self._lock:
            if self._activas != 1 or self._reiniciando:
                return False

            self._reiniciando = True
            return True

    def terminar_peticion(self) -> None:
        with self._lock:
            self._activas -= 1
            self.ultimo_uso = self._reloj()

            if self._activas == 0:
                self._reiniciando = False

    def permitir_escritura(self, visitante: str) -> bool:
        with self._lock:
            ahora = self._reloj()
            recientes = [t for t in self._escrituras.get(visitante, []) if ahora - t < 60]
            if len(recientes) >= ESCRITURAS_POR_MINUTO:
                self._escrituras[visitante] = recientes
                return False
            recientes.append(ahora)
            self._escrituras[visitante] = recientes
            return True


async def guardia_demo(request: Request, siguiente):
    """Middleware de la demo pública: limpia tras inactividad y limita escrituras."""
    if request.url.path == "/api/health" and request.method in {"GET", "HEAD"}:
        return await siguiente(request)

    guardia: GuardiaDemo = request.app.guardia_demo

    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        visitante = request.client.host if request.client else "desconocido"
        if not guardia.permitir_escritura(visitante):
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "codigo": "DEMASIADAS_SOLICITUDES",
                        "mensaje": "Vas muy rápido. Espera un minuto y vuelve a intentar.",
                    }
                },
            )
    reinicio_manual = request.method == "POST" and request.url.path == "/api/demo/reiniciar"

    reinicio_automatico = guardia.iniciar_peticion(
        reinicio_manual=reinicio_manual,
    )

    if reinicio_automatico is None:
        return JSONResponse(
            status_code=409,
            content={
                "error": {
                    "codigo": "DEMO_OCUPADA",
                    "mensaje": "La demo se está reiniciando. Intenta nuevamente.",
                },
            },
        )

    try:
        if reinicio_automatico:
            await run_in_threadpool(reiniciar_estado, request.app)

        return await siguiente(request)
    finally:
        guardia.terminar_peticion()


def proteger(app, guardia: GuardiaDemo | None = None) -> None:
    """En modo demo: reinicio por inactividad y límite de escrituras por visitante."""
    # Vive en la app (no en app.state) para sobrevivir a los reinicios del estado.
    app.guardia_demo = guardia or GuardiaDemo()
    app.middleware("http")(guardia_demo)
