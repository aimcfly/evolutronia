"""Versioned persistence for application state."""

from dataclasses import dataclass, field
from typing import Literal

from pydantic import TypeAdapter
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from evolutronia.application.aprobaciones import ApprovalChallenge
from evolutronia.application.compras import PurchaseResult
from evolutronia.application.finanzas import _Mes, _Reparto
from evolutronia.domain.mapa import Gasto
from evolutronia.domain.models import Movimiento, PlanReparto, Razon


class StateConflict(RuntimeError):
    """The stored revision does not match the expected revision."""


class SQLiteStateStore:
    def __init__(self, database_url: str):
        url = make_url(database_url)

        if url.get_backend_name() != "sqlite":
            raise ValueError("SQLite database required")

        if not url.database or url.database == ":memory:":
            raise ValueError("Persistent database file required")

        self._engine = create_engine(
            url,
            connect_args={"timeout": 30},
        )

        with self._engine.begin() as connection:
            connection.exec_driver_sql(
                """
                CREATE TABLE IF NOT EXISTS estado_aplicacion (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    revision INTEGER NOT NULL CHECK (revision > 0),
                    contenido BLOB NOT NULL
                )
                """
            )

    def load(self) -> tuple[int, bytes] | None:
        with self._engine.connect() as connection:
            row = connection.exec_driver_sql(
                """
                SELECT revision, contenido
                FROM estado_aplicacion
                WHERE id = 1
                """
            ).first()

            if row is None:
                return None

            return int(row.revision), bytes(row.contenido)

    def save(
        self,
        content: bytes,
        *,
        expected_revision: int | None,
    ) -> int:
        if not isinstance(content, bytes):
            raise TypeError("State content must be bytes")

        if expected_revision is not None:
            if type(expected_revision) is not int:
                raise TypeError("Revision must be an integer")

            if expected_revision < 1:
                raise ValueError("Invalid revision")

        with self._engine.begin() as connection:
            if expected_revision is None:
                revision = 1

                result = connection.exec_driver_sql(
                    """
                    INSERT INTO estado_aplicacion
                        (id, revision, contenido)
                    VALUES (1, ?, ?)
                    ON CONFLICT(id) DO NOTHING
                    """,
                    (revision, content),
                )
            else:
                revision = expected_revision + 1

                result = connection.exec_driver_sql(
                    """
                    UPDATE estado_aplicacion
                    SET revision = ?, contenido = ?
                    WHERE id = 1 AND revision = ?
                    """,
                    (
                        revision,
                        content,
                        expected_revision,
                    ),
                )

            if result.rowcount != 1:
                raise StateConflict("Application state revision conflict")

        return revision

    def close(self) -> None:
        self._engine.dispose()


@dataclass
class PurchaseState:
    requests: dict[str, PurchaseResult]
    challenges: dict[str, ApprovalChallenge]
    receipts: dict[str, Movimiento]
    version: Literal[1] = 1


_purchase_adapter = TypeAdapter(PurchaseState)


def encode_purchase_state(state: PurchaseState) -> bytes:
    return _purchase_adapter.dump_json(state)


def decode_purchase_state(content: bytes) -> PurchaseState:
    return _purchase_adapter.validate_json(content)


@dataclass
class FinanceState:
    plan: PlanReparto
    month: _Mes
    distributions: dict[str, _Reparto]
    registered_expenses: dict[str, tuple[Gasto, tuple[Razon, ...]]] = field(default_factory=dict)
    version: Literal[1] = 1


_finance_adapter = TypeAdapter(FinanceState)


def encode_finance_state(state: FinanceState) -> bytes:
    return _finance_adapter.dump_json(state)


def decode_finance_state(content: bytes) -> FinanceState:
    return _finance_adapter.validate_json(content)
