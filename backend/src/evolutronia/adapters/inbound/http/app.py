"""Entrada HTTP (Flask). Aquí solo se traduce HTTP <-> casos de uso.

Los endpoints del contrato (docs/contrato-api.yaml) se agregan como blueprints
en este paquete. Ninguna regla de negocio vive aquí.
"""

from __future__ import annotations

from flask import Flask


def crear_app() -> Flask:
    app = Flask(__name__)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"estado": "ok"}

    return app
