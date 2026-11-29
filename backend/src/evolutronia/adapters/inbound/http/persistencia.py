"""Atomic persistence for the single-worker simulated demo."""

import logging
from asyncio import Lock
from dataclasses import dataclass
from typing import Literal

from anyio import CancelScope
from fastapi.responses import JSONResponse
from pydantic import TypeAdapter
from starlette.concurrency import run_in_threadpool
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from evolutronia.adapters.outbound.belo.simulado import (
    SimulatedBeloGateway,
)
from evolutronia.adapters.outbound.sqlite.estado import (
    SQLiteStateStore,
)
from evolutronia.adapters.outbound.sqlite.estado_servicios import (
    ServiceState,
    capture_services,
    restore_services,
)

logger = logging.getLogger(__name__)


@dataclass
class ApplicationSnapshot:
    wallet: str
    services: ServiceState
    version: Literal[1] = 1


_adapter = TypeAdapter(ApplicationSnapshot)


def capture(state) -> ApplicationSnapshot:
    wallet = state.belo

    if not isinstance(wallet, SimulatedBeloGateway) or wallet._store is not None:
        raise TypeError("An in-memory simulated wallet is required")

    return ApplicationSnapshot(
        wallet=wallet._serialize(),
        services=capture_services(state),
    )


def restore(state, snapshot: ApplicationSnapshot) -> None:
    restore_services(state, snapshot.services)
    state.belo._restore(snapshot.wallet)


class PersistentState:
    def __init__(self, owner, database_url: str):
        self.owner = owner
        self.store = SQLiteStateStore(database_url)
        self.revision: int | None = None
        self.lock = Lock()

    def restore_existing(self) -> bool:
        saved = self.store.load()

        if saved is None:
            return False

        revision, content = saved

        snapshot = _adapter.validate_json(content)
        restore(self.owner.state, snapshot)

        self.revision = revision

        return True

    def initialize(self) -> None:
        snapshot = capture(self.owner.state)

        self.revision = self.store.save(
            _adapter.dump_json(snapshot),
            expected_revision=None,
        )

    def is_current(self) -> bool:
        saved = self.store.load()

        return saved is not None and saved[0] == self.revision

    def commit(self, snapshot: ApplicationSnapshot) -> None:
        self.revision = self.store.save(
            _adapter.dump_json(snapshot),
            expected_revision=self.revision,
        )


class PersistenceMiddleware:
    """Serialize API requests and commit before sending a response."""

    def __init__(
        self,
        app: ASGIApp,
        coordinator: PersistentState,
    ):
        self.app = app
        self.coordinator = coordinator

    @staticmethod
    def unavailable() -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "codigo": "PERSISTENCIA_NO_DISPONIBLE",
                    "mensaje": ("No se pudo guardar el estado. Intenta nuevamente."),
                }
            },
        )

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if (
            scope["type"] != "http"
            or not scope["path"].startswith("/api/")
            or scope["path"] == "/api/health"
        ):
            await self.app(scope, receive, send)
            return

        coordinator = self.coordinator

        async with coordinator.lock:
            with CancelScope(shield=True):
                await self._process(
                    scope,
                    receive,
                    send,
                )

    async def _process(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        coordinator = self.coordinator
        owner = coordinator.owner

        try:
            current = await run_in_threadpool(coordinator.is_current)
        except Exception as error:
            logger.error(
                "State read failed: %s",
                type(error).__name__,
            )
            await self.unavailable()(scope, receive, send)
            return

        if not current:
            await self.unavailable()(scope, receive, send)
            return

        previous_state = owner.state
        before = capture(previous_state)

        messages: list[Message] = []

        async def buffered_send(message: Message) -> None:
            messages.append(message.copy())

        def rollback() -> None:
            owner.state = previous_state
            restore(owner.state, before)

        try:
            await self.app(
                scope,
                receive,
                buffered_send,
            )

            status = next(
                message["status"]
                for message in messages
                if message["type"] == "http.response.start"
            )

            if status >= 500:
                rollback()
            else:
                after = capture(owner.state)

                if after != before:
                    try:
                        await run_in_threadpool(
                            coordinator.commit,
                            after,
                        )
                    except Exception as error:
                        rollback()

                        logger.error(
                            "State commit failed: %s",
                            type(error).__name__,
                        )

                        await self.unavailable()(
                            scope,
                            receive,
                            send,
                        )
                        return

        except BaseException:
            rollback()
            raise

        for message in messages:
            await send(message)
