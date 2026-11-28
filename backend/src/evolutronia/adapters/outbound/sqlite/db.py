from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker


Base = declarative_base()



def crear_motor(url: str = "sqlite:///evolutronia.db"):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args)


def crear_sesion_factory(url: str = "sqlite:///evolutronia.db") -> sessionmaker[Session]:
    engine = crear_motor(url)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)
