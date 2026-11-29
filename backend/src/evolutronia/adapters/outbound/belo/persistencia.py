"""Transactional storage for the simulated Belo wallet."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.engine import Connection, make_url


class SQLiteBeloStore:
    def __init__(self, database_url: str, initial_state: str):
        url = make_url(database_url)

        if url.get_backend_name() != "sqlite":
            raise ValueError("SQLite database required")

        if not url.database or url.database == ":memory:":
            raise ValueError("Persistent database file required")

        self._engine = create_engine(
            url,
            connect_args={"timeout": 30},
        )

        with self.transaction(write=True) as connection:
            connection.exec_driver_sql(
                """
                CREATE TABLE IF NOT EXISTS belo_estado (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    estado TEXT NOT NULL
                )
                """
            )

            connection.exec_driver_sql(
                """
                INSERT INTO belo_estado (id, estado)
                VALUES (1, ?)
                ON CONFLICT(id) DO NOTHING
                """,
                (initial_state,),
            )

    @contextmanager
    def transaction(self, *, write: bool) -> Iterator[Connection]:
        with self._engine.connect() as connection:
            connection.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")

            try:
                yield connection
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    @staticmethod
    def load(connection: Connection) -> str:
        return connection.exec_driver_sql(
            "SELECT estado FROM belo_estado WHERE id = 1"
        ).scalar_one()

    @staticmethod
    def save(connection: Connection, state: str) -> None:
        result = connection.exec_driver_sql(
            "UPDATE belo_estado SET estado = ? WHERE id = 1",
            (state,),
        )

        if result.rowcount != 1:
            raise RuntimeError("Wallet state missing")
