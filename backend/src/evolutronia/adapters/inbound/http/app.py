"""Entrada HTTP (Flask). Aquí solo se traduce HTTP <-> casos de uso.

Cada recurso del contrato (docs/contrato-api.yaml) es un blueprint en este
paquete y se registra en `crear_app`. Ninguna regla de negocio vive aquí.
"""

from __future__ import annotations

from flask import Flask

from evolutronia.adapters.inbound.http import salud


def crear_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(salud.bp)
    return app
