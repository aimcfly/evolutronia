"""Estado del servicio. Sirve de ejemplo: un blueprint por recurso del contrato."""

from __future__ import annotations

from flask import Blueprint

bp = Blueprint("salud", __name__, url_prefix="/api")


@bp.get("/health")
def health() -> dict[str, str]:
    return {"estado": "ok"}
