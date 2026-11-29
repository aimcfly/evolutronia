"""El embudo completo de una compra: filtros → coincidencia → mes → veredicto.

Ante la duda, pedir aprobación. EJECUTAR exige todo a la vez: modo automático
activado por la persona, monto dentro del tope automático, coincidencia sobre
el umbral, todos los requisitos verificados por el código y el mes holgado.
Ver docs/motor-decisiones.md.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import replace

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
from evolutronia.domain.revision_modelo import sin_modelo

# Revisor opcional de finalistas (Jev). Recibe y devuelve candidatos.
Revisor = Callable[[SolicitudCompra, tuple[Candidato, ...]], tuple[Candidato, ...]]

# Razones que, si aparecen, impiden la compra automática.
BLOQUEAN_AUTOMATICO = {"COMPROMETE_OBLIGACIONES", "GASTO_INUSUAL"}


def decidir(
    solicitud: SolicitudCompra,
    productos: Iterable[Producto],
    cuenta: CuentaAgente,
    historial: HistorialCompras,
    situacion: SituacionFinanciera,
    revisar: Revisor | None = None,
) -> Decision:
    if cuenta.reglas.congelado:
        congelado = Razon(
            "AGENTE_CONGELADO",
            "Congelaste al agente: no compra nada hasta que lo liberes.",
            cumple=False,
        )
        return Decision(Veredicto.RECHAZAR, None, (), (congelado,))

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
    if revisar is not None:
        top = _revisar_con_seguridad(revisar, solicitud, top)
    elegido, alternativas = top[0], top[1:]

    mes = revisar_mes(elegido.producto.precio, elegido.producto.categoria, situacion, historial)
    bloqueos = _bloqueos_automatico(cuenta.reglas, elegido)
    mes_bloquea = any(r.codigo in BLOQUEAN_AUTOMATICO for r in mes)
    veredicto = Veredicto.PEDIR_APROBACION if bloqueos or mes_bloquea else Veredicto.EJECUTAR
    return Decision(veredicto, elegido, alternativas, tuple(bloqueos) + mes)


def _revisar_con_seguridad(
    revisar: Revisor, solicitud: SolicitudCompra, top: tuple[Candidato, ...]
) -> tuple[Candidato, ...]:
    """El revisor solo puede reordenar y anotar los finalistas que ya pasaron.

    Si falla, sigue el motor por reglas (`SIN_MODELO`). Si devuelve productos que
    no estaban, se ignoran; si omite alguno, vuelve al final sin revisión.
    """
    try:
        revisados = tuple(revisar(solicitud, top))
    except Exception:  # noqa: BLE001 — cualquier fallo del modelo cae a reglas
        return sin_modelo(solicitud, top)

    originales = {c.producto.id: c for c in top}
    limpios: list[Candidato] = []
    vistos: set[str] = set()
    for c in revisados:
        original = originales.get(c.producto.id)
        if original is None or c.producto.id in vistos:
            continue
        vistos.add(c.producto.id)
        limpios.append(replace(c, producto=original.producto))
    faltantes = tuple(c for c in top if c.producto.id not in vistos)
    limpios.extend(sin_modelo(solicitud, faltantes) if faltantes else ())
    return tuple(limpios)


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

    if any(r.codigo == "TEXTO_SOSPECHOSO" for r in elegido.razones):
        bloqueos.append(
            Razon(
                "TEXTO_SOSPECHOSO",
                "El producto trae instrucciones en su texto; necesito que lo revises tú.",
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
