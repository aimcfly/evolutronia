from __future__ import annotations

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session, declarative_base, sessionmaker

Base = declarative_base()


def crear_motor(url: str = "sqlite:///evolutronia.db"):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args)


def crear_sesion_factory(url: str = "sqlite:///evolutronia.db") -> sessionmaker[Session]:
    engine = crear_motor(url)
    Base.metadata.create_all(engine)

    if engine.dialect.name == "sqlite":
        with engine.begin() as connection:
            columns = {
                column["name"] for column in inspect(connection).get_columns("cuentas_agente")
            }

            if "congelado" not in columns:
                connection.exec_driver_sql(
                    "ALTER TABLE cuentas_agente ADD COLUMN congelado BOOLEAN NOT NULL DEFAULT 1"
                )

    return sessionmaker(bind=engine, expire_on_commit=False)
