from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from evolutronia.adapters.outbound.sqlite.db import crear_sesion_factory
from evolutronia.adapters.outbound.sqlite.repositorios import SQLiteRepositorioAgentes
from evolutronia.domain.models import CuentaAgente, Dinero, Reglas

router = APIRouter(prefix="/api/agentes", tags=["agentes"])


class AgenteDatos(BaseModel):
    id: str = Field(min_length=1, max_length=120)
    nombre: str = Field(min_length=1, max_length=200)
    cupo_centavos: int = Field(ge=0)
    moneda: str = Field("USD", min_length=1, max_length=16)
    tope_por_compra_centavos: int = Field(ge=0)
    categorias_permitidas: list[str] = []
    marcas_vetadas: list[str] = []
    comercios_vinculados: list[str] = []
    umbral_coincidencia: int = Field(80, ge=0, le=100)
    automatico: bool = False
    tope_automatico_centavos: int | None = Field(None, ge=0)

    @model_validator(mode="after")
    def revisar_topes(self):
        tope = self.tope_automatico_centavos
        if self.automatico and tope is None:
            raise ValueError("El modo automático requiere un tope")
        if tope is not None and tope > self.tope_por_compra_centavos:
            raise ValueError("El tope automático supera el tope por compra")
        return self


@lru_cache
def obtener_repo() -> SQLiteRepositorioAgentes:
    return SQLiteRepositorioAgentes(crear_sesion_factory())


Repo = Annotated[SQLiteRepositorioAgentes, Depends(obtener_repo)]


def a_respuesta(a: CuentaAgente) -> AgenteDatos:
    r = a.reglas
    return AgenteDatos(
        id=a.id,
        nombre=a.nombre,
        cupo_centavos=a.cupo_disponible.centavos,
        moneda=a.cupo_disponible.moneda,
        tope_por_compra_centavos=r.tope_por_compra.centavos,
        categorias_permitidas=sorted(r.categorias_permitidas),
        marcas_vetadas=sorted(r.marcas_vetadas),
        comercios_vinculados=sorted(r.comercios_vinculados),
        umbral_coincidencia=r.umbral_coincidencia,
        automatico=r.automatico,
        tope_automatico_centavos=r.tope_automatico.centavos if r.tope_automatico else None,
    )


@router.post("", status_code=201)
def crear(datos: AgenteDatos, repo: Repo) -> AgenteDatos:
    if repo.obtener(datos.id) is not None:
        raise HTTPException(409, "Ya existe un agente con ese id")
    tope_auto = datos.tope_automatico_centavos
    reglas = Reglas(
        tope_por_compra=Dinero(datos.tope_por_compra_centavos, datos.moneda),
        categorias_permitidas=frozenset(datos.categorias_permitidas),
        marcas_vetadas=frozenset(datos.marcas_vetadas),
        comercios_vinculados=frozenset(datos.comercios_vinculados),
        umbral_coincidencia=datos.umbral_coincidencia,
        automatico=datos.automatico,
        tope_automatico=None if tope_auto is None else Dinero(tope_auto, datos.moneda),
    )
    cupo = Dinero(datos.cupo_centavos, datos.moneda)
    agente = CuentaAgente(datos.id, datos.nombre, cupo, reglas)
    repo.guardar(agente)
    return a_respuesta(agente)


@router.get("/{agente_id}")
def consultar(agente_id: str, repo: Repo) -> AgenteDatos:
    agente = repo.obtener(agente_id)
    if agente is None:
        raise HTTPException(404, "Agente no encontrado")
    return a_respuesta(agente)
