"""Mes de ejemplo de la demo: todo pasa por los mismos servicios que usa la app.

Así los números cuadran en todas las pantallas (mapa, alcancías, cupo del agente):
nada se escribe a mano. Datos inventados; ninguna persona ni cuenta real.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from evolutronia.application.agentes import AgentService
from evolutronia.application.finanzas import FinanzasService
from evolutronia.application.ports import BeloGateway
from evolutronia.domain.ingresos import TipoIngreso
from evolutronia.domain.mapa import Actor
from evolutronia.domain.models import (
    Dinero,
    EstadoOperacion,
    Operacion,
    PlanReparto,
    ReglaReparto,
    Reglas,
    SolicitudCompra,
    TipoAporte,
    TipoOperacion,
)

USD = "USD"

# Lo que entra en el mes (concepto, centavos, tipo).
INGRESOS = (
    ("PayPal", 60_000, TipoIngreso.PAGO_DE_CLIENTE),
    ("Cliente de Chile", 52_500, TipoIngreso.PAGO_DE_CLIENTE),
    ("Wise", 37_500, TipoIngreso.PAGO_DE_CLIENTE),
    ("Ventas de la tienda", 30_000, TipoIngreso.PAGO_DE_CLIENTE),
)
SALDO_INICIAL = sum(c for _, c, _ in INGRESOS)

# Compras del agente (destino, centavos, actor). La suscripción aparece dos veces
# el mismo día para mostrar la alerta de cobro duplicado.
COMPRAS = (
    ("Cargador 65 W", 3_905, Actor.AGENTE_CON_APROBACION),
    ("Repuesto de teclado", 3_150, Actor.AGENTE_CON_APROBACION),
    ("Insumos de empaque", 2_500, Actor.AGENTE_CON_APROBACION),
    ("Componentes", 1_840, Actor.AGENTE_AUTORIZACION_PREVIA),
    ("Suscripción de diseño", 1_200, Actor.AGENTE_AUTORIZACION_PREVIA),
    ("Suscripción de diseño", 1_200, Actor.AGENTE_AUTORIZACION_PREVIA),
)


@dataclass(frozen=True)
class MesDemo:
    agente_id: str


def reglas_demo() -> Reglas:
    return Reglas(
        tope_por_compra=Dinero(5_000, USD),
        categorias_permitidas=frozenset(
            {"electronica", "componentes", "insumos", "software", "oficina"}
        ),
        marcas_vetadas=frozenset({"Voltix"}),
        comercios_vinculados=frozenset({"tienda-demo", "electro-andina"}),
        umbral_coincidencia=80,
        automatico=True,
        tope_automatico=Dinero(2_000, USD),
    )


def plan_demo(agente_id: str) -> PlanReparto:
    # Porcentajes: cada ingreso se reparte igual, entre como entre en el mes.
    pct = TipoAporte.PORCENTAJE
    return PlanReparto(
        reglas=(
            ReglaReparto("alquiler", pct, 28),
            ReglaReparto("impuestos", pct, 15),
            ReglaReparto("emergencia", pct, 10, moneda="COLt"),
            ReglaReparto("servicios", pct, 7),
            ReglaReparto(f"agente:{agente_id}", pct, 10),
        )
    )


def sembrar_mes(belo: BeloGateway, agentes: AgentService, finanzas: FinanzasService) -> MesDemo:
    agente = agentes.create(
        "Agente de compras", Dinero(0, USD), reglas_demo(), key=f"demo-{uuid4().hex}"
    )
    finanzas.reemplazar_plan(plan_demo(agente.id))

    for concepto, centavos, tipo in INGRESOS:
        _, operacion = finanzas.registrar_ingreso(Dinero(centavos, USD), concepto, tipo)
        finanzas.ejecutar_reparto(operacion.id)

    for destino, centavos, actor in COMPRAS:
        monto = Dinero(centavos, USD)
        compra = Operacion(
            id=f"op-demo-{uuid4().hex[:10]}",
            tipo=TipoOperacion.COMPRA,
            monto=monto,
            estado=EstadoOperacion.APROBADA,
            vence_en=datetime.now(UTC) + timedelta(minutes=15),
            clave_idempotencia=uuid4().hex,
            agente_id=agente.id,
            solicitud_id=f"sol-demo-{uuid4().hex[:8]}",
        )
        belo.pagar(compra)
        finanzas.registrar_gasto(f"agente:{agente.id}", destino, monto, actor)

    return MesDemo(agente_id=agente.id)


def sembrar_compra_pendiente(compras, agente_id: str) -> None:
    """Deja una compra esperando código, para que la bandeja de la demo no arranque vacía."""
    compras.submit(
        SolicitudCompra(
            id=f"{agente_id}:demo-cargador",
            agente_id=agente_id,
            descripcion="cargador usb-c 65 w para laptop",
            categoria="electronica",
            presupuesto_max=Dinero(4_000, USD),
            atributos={"potencia": "65W", "conector": "USB-C"},
        )
    )
