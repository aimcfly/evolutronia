"""Entidades y valores del dominio.

Es el vocabulario común del equipo: los casos de uso, los adaptadores y el
contrato HTTP (docs/contrato-api.yaml) usan estos mismos nombres.

La plata se guarda siempre en centavos enteros. Nunca float.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


@dataclass(frozen=True)
class Dinero:
    centavos: int
    moneda: str = "USD"

    def __post_init__(self) -> None:
        if isinstance(self.centavos, bool) or not isinstance(self.centavos, int):
            raise TypeError("Dinero.centavos debe ser un entero")

    def _misma_moneda(self, otro: Dinero) -> None:
        if self.moneda != otro.moneda:
            raise ValueError(f"No se pueden operar {self.moneda} y {otro.moneda} sin convertir")

    def __add__(self, otro: Dinero) -> Dinero:
        self._misma_moneda(otro)
        return Dinero(self.centavos + otro.centavos, self.moneda)

    def __sub__(self, otro: Dinero) -> Dinero:
        self._misma_moneda(otro)
        return Dinero(self.centavos - otro.centavos, self.moneda)

    def __le__(self, otro: Dinero) -> bool:
        self._misma_moneda(otro)
        return self.centavos <= otro.centavos

    def __lt__(self, otro: Dinero) -> bool:
        self._misma_moneda(otro)
        return self.centavos < otro.centavos


class Veredicto(StrEnum):
    EJECUTAR = "EJECUTAR"
    PEDIR_APROBACION = "PEDIR_APROBACION"
    RECHAZAR = "RECHAZAR"


class TipoOperacion(StrEnum):
    COMPRA = "COMPRA"
    REPARTO = "REPARTO"


class TipoAporte(StrEnum):
    FIJO = "FIJO"  # un monto exacto (alquiler)
    PORCENTAJE = "PORCENTAJE"  # un % del ingreso (impuestos)


class EstadoOperacion(StrEnum):
    PENDIENTE = "PENDIENTE"
    APROBADA = "APROBADA"
    RECHAZADA = "RECHAZADA"
    VENCIDA = "VENCIDA"
    EJECUTADA = "EJECUTADA"


@dataclass(frozen=True)
class Reglas:
    """Lo que la persona le permite al agente. El agente no las puede cambiar."""

    tope_por_compra: Dinero
    categorias_permitidas: frozenset[str] = frozenset()  # vacío = cualquiera
    marcas_vetadas: frozenset[str] = frozenset()
    # Comercios donde la persona autorizó comprar. Vacío = cualquiera.
    comercios_vinculados: frozenset[str] = frozenset()
    umbral_coincidencia: int = 80  # 0-100
    # Por defecto toda compra pide aprobación. El modo automático lo activa la
    # persona y tiene su propio tope, menor o igual al tope por compra.
    automatico: bool = False
    tope_automatico: Dinero | None = None
    # Botón de pánico: si está congelado, el agente no compra nada hasta que la persona lo libere.
    congelado: bool = False


@dataclass(frozen=True)
class CuentaAgente:
    """Subcuenta con cupo: el agente solo puede gastar lo que hay aquí.

    En Belo es una alcancía: `cupo_disponible` es su saldo.
    """

    id: str
    nombre: str
    cupo_disponible: Dinero
    reglas: Reglas


@dataclass(frozen=True)
class SolicitudCompra:
    id: str
    agente_id: str
    descripcion: str
    categoria: str
    presupuesto_max: Dinero
    # Requisitos del producto: {"voltaje": "19V", "conector": "USB-C"}
    atributos: dict[str, str] = field(default_factory=dict)
    marcas_preferidas: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Producto:
    id: str
    titulo: str
    marca: str
    categoria: str
    precio: Dinero
    comercio: str
    atributos: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Razon:
    """Un paso del embudo. `codigo` es estable (para pruebas y UI); `texto` es para la persona."""

    codigo: str
    texto: str
    cumple: bool


@dataclass(frozen=True)
class Candidato:
    producto: Producto
    coincidencia: int  # 0-100
    razones: tuple[Razon, ...] = ()


@dataclass(frozen=True)
class SituacionFinanciera:
    """Foto del mes para el control de ingresos variables."""

    ingresos_del_mes: Dinero
    obligaciones_reservadas: Dinero  # alquiler, impuestos, fondo de emergencia
    gastado_en_el_mes: Dinero


@dataclass(frozen=True)
class HistorialCompras:
    """Lo que el motor sabe de compras anteriores (el «cerebro»)."""

    compras_por_marca: dict[str, int] = field(default_factory=dict)
    precio_habitual_por_categoria: dict[str, Dinero] = field(default_factory=dict)


@dataclass(frozen=True)
class ReglaReparto:
    """Un renglón del plan de reparto. El orden en el plan es la prioridad."""

    alcancia: str  # "alquiler", "impuestos", "emergencia", "agente:<id>"
    tipo: TipoAporte
    valor: int  # centavos si es FIJO; porcentaje 0-100 si es PORCENTAJE
    # Moneda en la que se guarda (ej. "USDT" para el colchón). None = la del ingreso.
    moneda: str | None = None


@dataclass(frozen=True)
class PlanReparto:
    reglas: tuple[ReglaReparto, ...] = ()


@dataclass(frozen=True)
class AporteReparto:
    alcancia: str
    pedido: Dinero  # lo que el plan pedía
    asignado: Dinero  # lo que alcanzó
    razon: Razon
    moneda_destino: str | None = None  # si se convierte al guardar (simulado)


@dataclass(frozen=True)
class PropuestaReparto:
    """Cómo se repartiría un ingreso. No mueve plata hasta que la persona aprueba."""

    ingreso: Dinero
    aportes: tuple[AporteReparto, ...]
    libre: Dinero  # lo que queda en el saldo principal


@dataclass(frozen=True)
class Decision:
    veredicto: Veredicto
    elegido: Candidato | None
    alternativas: tuple[Candidato, ...]
    razones: tuple[Razon, ...]


@dataclass(frozen=True)
class Operacion:
    """Movimiento de plata propuesto. No se ejecuta hasta estar aprobado."""

    id: str
    tipo: TipoOperacion
    monto: Dinero
    estado: EstadoOperacion
    vence_en: datetime
    clave_idempotencia: str
    agente_id: str | None = None  # en COMPRA
    solicitud_id: str | None = None  # en COMPRA


@dataclass(frozen=True)
class Movimiento:
    """Renglón del historial. Solo se agregan; no se editan ni se borran."""

    id: str
    operacion_id: str
    tipo: TipoOperacion
    monto: Dinero
    fecha: datetime
    explicacion: str  # qué hizo, por qué y con cuánta plata, en lenguaje simple
    agente_id: str | None = None  # en COMPRA
