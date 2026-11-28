"""Entrada HTTP (FastAPI). Aquí solo se traduce HTTP <-> casos de uso.

Cada recurso del contrato (docs/contrato-api.yaml) es un router en este
paquete y se registra en `crear_app`. Ninguna regla de negocio vive aquí.
"""

from __future__ import annotations

from fastapi import FastAPI

from evolutronia.adapters.inbound.http import salud

from evolutronia.adapters.inbound.http.agentes import router as router_agentes


def crear_app() -> FastAPI:
    app = FastAPI(title="Evolutronia", version="0.1.0")
    app.include_router(salud.router)
    app.include_router(router_agentes)
    return app


app = crear_app()

app = crear_app()
