"""Entrada HTTP (FastAPI). Aquí solo se traduce HTTP <-> casos de uso.

Cada recurso del contrato (docs/contrato-api.yaml) es un router en este
paquete y se registra en `crear_app`. Ninguna regla de negocio vive aquí.
"""

import os
from threading import RLock

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from evolutronia.adapters.inbound.http import (
    agentes,
    aprobaciones,
    compras,
    controles,
    demo,
    finanzas,
    salud,
)
from evolutronia.adapters.inbound.http.persistencia import (
    PersistenceMiddleware,
    PersistentState,
)
from evolutronia.adapters.outbound.agentes_memoria import (
    InMemoryAgentRepository,
)
from evolutronia.adapters.outbound.belo.simulado import (
    SimulatedBeloGateway,
)
from evolutronia.adapters.outbound.catalogo.simulado import CatalogoSimulado
from evolutronia.adapters.outbound.finanzas_memoria import InMemoryFinanzasRepository
from evolutronia.adapters.outbound.memoria import MovimientosEnMemoria, OperacionesEnMemoria
from evolutronia.adapters.outbound.puntuador.jev import RevisorJev, revisor_desde_entorno
from evolutronia.application.agentes import AgentError, AgentService
from evolutronia.application.aprobaciones import ApprovalService
from evolutronia.application.compras import PurchaseService
from evolutronia.application.demo import SALDO_INICIAL, sembrar_compra_pendiente, sembrar_mes
from evolutronia.application.finanzas import FinanzasError, FinanzasService
from evolutronia.application.integracion import (
    AprobacionConFinanzas,
    CompraConAprobacion,
    ExplicadorPlantilla,
    FinanzasComoRepositorio,
)
from evolutronia.application.ports import BeloGateway, RepositorioAgentes
from evolutronia.application.repartos_aprobacion import RepartosConAprobacion
from evolutronia.domain.models import Dinero


async def agent_error(
    request: Request,
    exc: AgentError,
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        content={
            "error": {
                "codigo": exc.code,
                "mensaje": exc.message,
            }
        },
    )


async def finanzas_error(
    request: Request,
    exc: FinanzasError,
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        content={"error": {"codigo": exc.code, "mensaje": exc.message}},
    )


async def validation_error(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    code = "REGLAS_INVALIDAS" if request.url.path.endswith("/reglas") else "DATOS_INVALIDOS"

    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "codigo": code,
                "mensaje": "Los datos enviados no son válidos.",
            }
        },
    )


def crear_app(
    *,
    belo: BeloGateway | None = None,
    repositorio_agentes: RepositorioAgentes | None = None,
    database_url: str | None = None,
) -> FastAPI:
    # En la versión pública (modo demo) no se publica la documentación interactiva.
    publica = demo.modo_demo()

    if database_url is not None:
        if not publica:
            raise ValueError("Persistent state is only supported in demo mode")

        if belo is not None or repositorio_agentes is not None:
            raise ValueError("Persistent mode requires default simulated services")

    app = FastAPI(
        title="Evolutronia",
        version="0.1.0",
        docs_url=None if publica else "/docs",
        redoc_url=None if publica else "/redoc",
        openapi_url=None if publica else "/openapi.json",
    )
    origenes = [
        o.strip() for o in os.environ.get("EVOLUTRONIA_ORIGENES", "").split(",") if o.strip()
    ]
    if origenes:
        # Solo los orígenes declarados (ej. https://demo.dominio) pueden llamar a la API.
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origenes,
            allow_methods=["GET", "POST", "PUT"],
            allow_headers=["Content-Type", "Idempotency-Key", "X-Demo-Token"],
        )

    if belo is None:
        inicial = SALDO_INICIAL if demo.modo_demo() else 100000
        belo = SimulatedBeloGateway(Dinero(inicial, "USD"))

    if repositorio_agentes is None:
        repositorio_agentes = InMemoryAgentRepository()

    app.state.belo = belo
    app.state.repositorio_agentes = repositorio_agentes
    transaction_lock = RLock()

    app.state.agent_service = AgentService(
        belo,
        repositorio_agentes,
        transaction_lock=transaction_lock,
    )

    # Jev es opcional: sin clave o con JEV_MODO apagado, todo sigue por reglas.
    revisor = revisor_desde_entorno()
    jev = revisor if isinstance(revisor, RevisorJev) else None
    app.state.revisor = revisor
    app.state.finanzas = FinanzasService(
        belo,
        InMemoryFinanzasRepository(),
        clasificador=jev.clasificar_ingreso if jev else None,
        vigia=jev.senales_cobro if jev else None,
    )

    # Compras y aprobaciones (servicios de Jose) unidos con finanzas y Jev.
    catalogo = CatalogoSimulado()
    operaciones = OperacionesEnMemoria()
    movimientos = MovimientosEnMemoria()
    finanzas_repo = FinanzasComoRepositorio(app.state.finanzas)
    servicio_compras = PurchaseService(
        belo,
        repositorio_agentes,
        catalogo,
        operaciones,
        movimientos,
        finanzas_repo,
        ExplicadorPlantilla(),
        reviewer=revisor,
    )
    servicio_aprobaciones = ApprovalService(
        belo,
        repositorio_agentes,
        catalogo,
        operaciones,
        movimientos,
        finanzas_repo,
        demo_mode=demo.modo_demo(),
        transaction_lock=transaction_lock,
    )
    app.state.purchase_service = CompraConAprobacion(
        servicio_compras, servicio_aprobaciones, repositorio_agentes
    )
    compras_aprobadas = AprobacionConFinanzas(
        servicio_aprobaciones, app.state.finanzas, app.state.purchase_service
    )

    app.state.approval_service = RepartosConAprobacion(
        compras_aprobadas,
        app.state.finanzas,
        movimientos,
        demo_mode=demo.modo_demo(),
    )

    app.add_exception_handler(AgentError, agent_error)
    app.add_exception_handler(FinanzasError, finanzas_error)
    app.add_exception_handler(
        RequestValidationError,
        validation_error,
    )

    app.include_router(salud.router)
    app.include_router(agentes.router)
    app.include_router(finanzas.router)
    app.include_router(controles.router)
    app.include_router(compras.router)
    app.include_router(aprobaciones.router)
    app.include_router(demo.router)

    # Modo demostración: arranca con el mes de ejemplo ya cargado.
    if demo.modo_demo():
        persistence = PersistentState(app, database_url) if database_url is not None else None

        recovered = persistence.restore_existing() if persistence is not None else False

        if not recovered:
            app.state.demo = sembrar_mes(belo, app.state.agent_service, app.state.finanzas)
            sembrar_compra_pendiente(app.state.purchase_service, app.state.demo.agente_id)

            if persistence is not None:
                persistence.initialize()

        demo.proteger(app)

        if persistence is not None:
            app.add_middleware(
                PersistenceMiddleware,
                coordinator=persistence,
            )

    return app


app = crear_app(
    database_url=(os.environ.get("EVOLUTRONIA_DATABASE_URL") or None) if demo.modo_demo() else None,
)
