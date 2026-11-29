from dataclasses import replace
from typing import Annotated

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, ConfigDict, Field

from evolutronia.application.agentes import AgentService
from evolutronia.domain.models import CuentaAgente, Dinero, Reglas

router = APIRouter(prefix="/api", tags=["agentes"])


class InputModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class MoneyInput(InputModel):
    centavos: int = Field(strict=True)
    moneda: str = Field(min_length=3, max_length=3)

    def to_domain(self) -> Dinero:
        return Dinero(self.centavos, self.moneda)


class RulesInput(InputModel):
    tope_por_compra: MoneyInput
    categorias_permitidas: frozenset[str] = frozenset()
    marcas_vetadas: frozenset[str] = frozenset()
    comercios_vinculados: frozenset[str] = frozenset()
    umbral_coincidencia: int = Field(strict=True, ge=0, le=100)
    automatico: bool = Field(strict=True)
    tope_automatico: MoneyInput | None = None

    def to_domain(self) -> Reglas:
        return Reglas(
            tope_por_compra=self.tope_por_compra.to_domain(),
            categorias_permitidas=self.categorias_permitidas,
            marcas_vetadas=self.marcas_vetadas,
            comercios_vinculados=self.comercios_vinculados,
            umbral_coincidencia=self.umbral_coincidencia,
            automatico=self.automatico,
            tope_automatico=(
                self.tope_automatico.to_domain() if self.tope_automatico is not None else None
            ),
        )


class AgentInput(InputModel):
    nombre: str = Field(min_length=1, max_length=100)
    cupo: MoneyInput
    reglas: RulesInput


class FundingInput(InputModel):
    monto: MoneyInput


IdempotencyKey = Annotated[
    str | None,
    Header(alias="Idempotency-Key", min_length=1, max_length=128),
]


def service(request: Request) -> AgentService:
    return request.app.state.agent_service


@router.get("/cuenta")
def get_account(request: Request) -> dict[str, Dinero]:
    return {"saldo_principal": service(request).balance()}


@router.get("/agentes")
def list_agents(request: Request) -> list[CuentaAgente]:
    return service(request).list()


@router.post("/agentes", status_code=201)
def create_agent(
    request: Request,
    body: AgentInput,
    key: IdempotencyKey = None,
) -> CuentaAgente:
    return service(request).create(
        body.nombre,
        body.cupo.to_domain(),
        body.reglas.to_domain(),
        key,
    )


@router.get("/agentes/{agenteId}")
def get_agent(request: Request, agenteId: str) -> CuentaAgente:
    return service(request).get(agenteId)


@router.put("/agentes/{agenteId}/reglas")
def update_rules(
    request: Request,
    agenteId: str,
    body: RulesInput,
) -> CuentaAgente:
    # Cambiar reglas no descongela al agente: eso solo se hace con /descongelar.
    actual = service(request).get(agenteId)
    return service(request).update_rules(
        agenteId,
        replace(body.to_domain(), congelado=actual.reglas.congelado),
    )


@router.post("/agentes/{agenteId}/cupo")
def fund_agent(
    request: Request,
    agenteId: str,
    body: FundingInput,
    key: IdempotencyKey = None,
) -> CuentaAgente:
    return service(request).fund(
        agenteId,
        body.monto.to_domain(),
        key,
    )
