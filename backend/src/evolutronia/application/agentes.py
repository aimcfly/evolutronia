from contextlib import AbstractContextManager
from dataclasses import replace
from threading import RLock
from uuid import uuid4

from evolutronia.application.ports import BeloGateway, RepositorioAgentes
from evolutronia.domain.models import CuentaAgente, Dinero, Reglas


class AgentError(Exception):
    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class AgentService:
    def __init__(
        self,
        belo: BeloGateway,
        repository: RepositorioAgentes,
        *,
        transaction_lock: AbstractContextManager[object] | None = None,
    ):
        self._belo = belo
        self._repository = repository
        self._lock = transaction_lock if transaction_lock is not None else RLock()
        self._creations: dict[str, tuple[str, Dinero, Reglas, str]] = {}

    def balance(self) -> Dinero:
        return self._belo.saldo_principal()

    def list(self) -> list[CuentaAgente]:
        with self._lock:
            return [self._refresh(agent) for agent in self._repository.listar()]

    def get(self, agent_id: str) -> CuentaAgente:
        with self._lock:
            agent = self._repository.obtener(agent_id)

            if agent is None:
                raise AgentError(
                    "AGENTE_NO_ENCONTRADO",
                    "El agente no existe.",
                    404,
                )

            return self._refresh(agent)

    def create(
        self,
        name: str,
        amount: Dinero,
        rules: Reglas,
        key: str | None = None,
    ) -> CuentaAgente:
        with self._lock:
            key = self._operation_key(key)

            if key in self._creations:
                previous = self._creations[key]

                if previous[:3] != (name, amount, rules):
                    raise AgentError(
                        "IDEMPOTENCIA_CONFLICTO",
                        "La clave ya pertenece a otra solicitud.",
                        409,
                    )

                return self.get(previous[3])

            if not name.strip():
                raise AgentError(
                    "NOMBRE_INVALIDO",
                    "El nombre es obligatorio.",
                    422,
                )

            self._validate_amount(amount, allow_zero=True)
            self._validate_rules(rules, amount.moneda)

            agent_id = uuid4().hex

            if amount.centavos > 0:
                self._transfer(
                    agent_id,
                    amount,
                    f"create:{agent_id}",
                )

            agent = CuentaAgente(
                id=agent_id,
                nombre=name,
                cupo_disponible=amount,
                reglas=rules,
            )

            self._repository.guardar(agent)
            self._creations[key] = (name, amount, rules, agent_id)

            return agent

    def update_rules(
        self,
        agent_id: str,
        rules: Reglas,
    ) -> CuentaAgente:
        with self._lock:
            agent = self.get(agent_id)

            rules = replace(
                rules,
                congelado=agent.reglas.congelado,
            )

            self._validate_rules(
                rules,
                agent.cupo_disponible.moneda,
            )

            updated = replace(agent, reglas=rules)
            self._repository.guardar(updated)

            return updated

    def set_frozen(
        self,
        agent_id: str,
        frozen: bool,
    ) -> CuentaAgente:
        with self._lock:
            agent = self.get(agent_id)

            rules = replace(
                agent.reglas,
                congelado=frozen,
            )

            updated = replace(agent, reglas=rules)
            self._repository.guardar(updated)

            return updated

    def fund(
        self,
        agent_id: str,
        amount: Dinero,
        key: str | None = None,
    ) -> CuentaAgente:
        with self._lock:
            agent = self.get(agent_id)
            key = self._operation_key(key)

            self._validate_amount(amount)

            self._transfer(
                agent_id,
                amount,
                f"fund:{agent_id}:{key}",
            )

            updated = self._refresh(agent)
            self._repository.guardar(updated)

            return updated

    def _refresh(self, agent: CuentaAgente) -> CuentaAgente:
        return replace(
            agent,
            cupo_disponible=self._belo.saldo_alcancia(f"agente:{agent.id}"),
        )

    def _transfer(
        self,
        agent_id: str,
        amount: Dinero,
        key: str,
    ) -> None:
        try:
            self._belo.mover_a_alcancia(
                f"agente:{agent_id}",
                amount,
                key,
            )
        except ValueError as exc:
            if str(exc) == "Insufficient funds":
                raise AgentError(
                    "SALDO_INSUFICIENTE",
                    "El saldo principal no es suficiente.",
                    409,
                ) from exc

            raise AgentError(
                "TRANSFERENCIA_INVALIDA",
                "No se pudo realizar la transferencia.",
                409,
            ) from exc

    def _validate_amount(
        self,
        amount: Dinero,
        allow_zero: bool = False,
    ) -> None:
        minimum = 0 if allow_zero else 1

        if amount.centavos < minimum:
            raise AgentError(
                "MONTO_INVALIDO",
                "El monto no es válido.",
                422,
            )

        if amount.moneda != self.balance().moneda:
            raise AgentError(
                "MONEDA_INVALIDA",
                "La moneda no coincide con la cuenta.",
                422,
            )

    @staticmethod
    def _validate_rules(rules: Reglas, currency: str) -> None:
        limit = rules.tope_por_compra
        automatic_limit = rules.tope_automatico

        valid = (
            limit.centavos > 0
            and limit.moneda == currency
            and 0 <= rules.umbral_coincidencia <= 100
        )

        if rules.automatico and automatic_limit is None:
            valid = False

        if automatic_limit is not None:
            valid = valid and (
                automatic_limit.moneda == currency
                and 0 < automatic_limit.centavos <= limit.centavos
            )

        if not valid:
            raise AgentError(
                "REGLAS_INVALIDAS",
                "Los límites o las reglas no son válidos.",
                422,
            )

    @staticmethod
    def _operation_key(key: str | None) -> str:
        if key is None:
            return uuid4().hex

        if not key.strip():
            raise AgentError(
                "CLAVE_INVALIDA",
                "La clave de idempotencia no es válida.",
                422,
            )

        return key
