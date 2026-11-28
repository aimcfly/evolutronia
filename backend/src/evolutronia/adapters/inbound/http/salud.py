"""Estado del servicio. Sirve de ejemplo: un router por recurso del contrato."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["salud"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"estado": "ok"}
