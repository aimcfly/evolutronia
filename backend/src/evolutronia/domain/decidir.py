"""El embudo completo de una compra: filtros → coincidencia → mes → veredicto.

Ante la duda, pedir aprobación. EJECUTAR exige todo a la vez: modo automático
activado por la persona, monto dentro del tope automático, coincidencia sobre
el umbral, todos los requisitos verificados por el código y el mes holgado.
Ver docs/motor-decisiones.md.
"""

from __future__ import annotations

from collections.abc import Iterable

from evolutronia.domain.coincidencia import finalistas, puntuar
from evolutronia.domain.control_financiero import revisar_mes
from evolutronia.domain.filtros import filtrar
from evolutronia.domain.models import (
    Candidato,
    CuentaAgente,
    Decision,
    HistorialCompras,
    Producto,
    Razon,
    Reglas,
    SituacionFinanciera,
    SolicitudCompra,
    Veredicto,
)

# Razones que, si aparecen, impiden la compra automática.
BLOQUEAN_AUTOMATICO = {"COMPROMETE_OBLIGACIONES", "GASTO_INUSUAL"}


def decidir(
    solicitud: SolicitudCompra,
    productos: Iterable[Producto],
    cuenta: CuentaAgente,
    historial: HistorialCompras,
    situacion: SituacionFinanciera,
) -> Decision:
    filtrado = filtrar(solicitud, productos, cuenta)
    if not filtrado.aprobados:
        razones = [
            Razon("SIN_CANDIDATOS", "Ningún producto cumple tus reglas.", cumple=False),
        ]
        for descarte in filtrado.descartados:
            for r in descarte.razones:
                texto = f"{descarte.producto.titulo}: {r.texto}"
                razones.append(Razon(r.codigo, texto, r.cumple))
        return Decision(Veredicto.RECHAZAR, None, (), tuple(razones))

    candidatos = [puntuar(solicitud, p, historial) for p in filtrado.aprobados]
    top = finalistas(candidatos)
    elegido, alternativas = top[0], top[1:]

    mes = revisar_mes(elegido.producto.precio, elegido.producto.categoria, situacion, historial)
    bloqueos = _bloqueos_automatico(cuenta.reglas, elegido)
    mes_bloquea = any(r.codigo in BLOQUEAN_AUTOMATICO for r in mes)
    veredicto = Veredicto.PEDIR_APROBACION if bloqueos or mes_bloquea else Veredicto.EJECUTAR
    return Decision(veredicto, elegido, alternativas, tuple(bloqueos) + mes)


def _bloqueos_automatico(reglas: Reglas, elegido: Candidato) -> list[Razon]:
    bloqueos: list[Razon] = []
    precio = elegido.producto.precio

    if not reglas.automatico:
        bloqueos.append(
            Razon(
                "AUTOMATICO_APAGADO",
                "Te pido aprobación porque no activaste la compra con autorización previa.",
                cumple=False,
            )
        )
    elif reglas.tope_automatico is None or reglas.tope_automatico < precio:
        bloqueos.append(
            Razon(
                "SUPERA_TOPE_AUTOMATICO",
                "Supera el monto que me dejaste comprar sin preguntarte.",
                cumple=False,
            )
        )

    if elegido.coincidencia < reglas.umbral_coincidencia:
        bloqueos.append(
            Razon(
                "BAJO_UMBRAL",
                f"Coincide en {elegido.coincidencia} % y pediste al menos "
                f"{reglas.umbral_coincidencia} %.",
                cumple=False,
            )
        )

    sin_verificar = any(
        r.codigo == "REQUISITO_SIN_DATO" or r.codigo.startswith("MODELO_") for r in elegido.razones
    )
    if sin_verificar:
        bloqueos.append(
            Razon(
                "REQUISITOS_SIN_VERIFICAR",
                "Hay requisitos que no pude comprobar con los datos del producto.",
                cumple=False,
            )
        )

    return bloqueos
