"""Paso 3 del embudo: revisión de los finalistas por el modelo de decisión (Jev).

Regla de un solo sentido: un «sí» del modelo nunca habilita la compra
automática. Toda razón `MODELO_*` deja el veredicto, como máximo, en pedir
aprobación (lo aplica `decidir`). El modelo solo puede quitar permisos.

Este módulo es código puro: arma la consulta con lista blanca de datos y
aplica las respuestas con umbrales fijos. La llamada de red vive en un
adaptador (`adapters/outbound/puntuador/`). Ver docs/consultas-modelo-decision.md.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from evolutronia.domain.coincidencia import PUNTOS_REQUISITOS
from evolutronia.domain.models import Candidato, Razon, SolicitudCompra

MAX_TITULO = 300
MAX_REQUISITOS = 4
MAX_ATRIBUTOS = 4

UMBRAL_CUMPLE = 0.85
UMBRAL_NO_CUMPLE = 0.15
UMBRAL_CONTRADICE = 0.30
MARGEN_MINIMO = 0.20
UMBRAL_INSTRUCCIONES = 0.30


@dataclass(frozen=True)
class ConsultaFinalista:
    """Lo único que viaja al modelo: datos del producto y requisitos técnicos.

    Nunca: ids, descripción libre de la persona, precio, cupo, comercio,
    historial ni nada de la persona.
    """

    titulo: str
    marca: str
    atributos: dict[str, str]  # los que la solicitud pide y el producto declara
    requisitos_pendientes: dict[str, str]  # los que el código no pudo resolver


@dataclass(frozen=True)
class RespuestaModelo:
    """Probabilidades que devuelve el modelo, ya leídas por el adaptador."""

    requisitos: dict[str, float] = field(default_factory=dict)  # clave → P(sí)
    contradice: dict[str, dict[str, float]] = field(default_factory=dict)
    instrucciones: float = 0.0  # P(el título trae órdenes para el agente)


def armar_consulta(solicitud: SolicitudCompra, candidato: Candidato) -> ConsultaFinalista:
    producto = candidato.producto
    pedidos = {k.strip().casefold(): v for k, v in solicitud.atributos.items()}
    declarados = {k.strip().casefold(): v for k, v in producto.atributos.items()}
    pendientes = {k: pedidos[k] for k in _pendientes(solicitud, candidato)}
    atributos = {k: declarados[k] for k in pedidos if k in declarados}
    return ConsultaFinalista(
        titulo=producto.titulo[:MAX_TITULO],
        marca=producto.marca,
        atributos=dict(list(atributos.items())[:MAX_ATRIBUTOS]),
        requisitos_pendientes=dict(list(pendientes.items())[:MAX_REQUISITOS]),
    )


def aplicar_revision(
    solicitud: SolicitudCompra,
    finalistas: tuple[Candidato, ...],
    respuestas: Mapping[str, RespuestaModelo | None],
) -> tuple[Candidato, ...]:
    """Aplica las respuestas por id de producto. Sin respuesta: `SIN_MODELO`."""
    total_pedidos = len(solicitud.atributos)
    revisados: list[tuple[bool, bool, Candidato]] = []

    for candidato in finalistas:
        respuesta = respuestas.get(candidato.producto.id)
        if respuesta is None:
            sin = Razon("SIN_MODELO", "No se consultó al modelo; decidieron las reglas.", True)
            revisados.append((False, False, replace(candidato, razones=(*candidato.razones, sin))))
            continue

        razones: list[Razon] = []
        nuevos_cumplidos = 0
        # Las razones REQUISITO_SIN_DATO salen en el orden de los atributos pedidos.
        pendientes = iter(_pendientes(solicitud, candidato))
        for r in candidato.razones:
            clave = next(pendientes, None) if r.codigo == "REQUISITO_SIN_DATO" else None
            if clave is None or clave not in respuesta.requisitos:
                razones.append(r)
                continue
            p = respuesta.requisitos[clave]
            if p >= UMBRAL_CUMPLE:
                nuevos_cumplidos += 1
                razones.append(
                    Razon("MODELO_REQ_CUMPLE", f"Según el modelo, cumple «{clave}».", True)
                )
            elif p <= UMBRAL_NO_CUMPLE:
                razones.append(
                    Razon("MODELO_REQ_NO_CUMPLE", f"Según el modelo, no cumple «{clave}».", False)
                )
            else:
                razones.append(
                    Razon("MODELO_REQ_DUDA", f"No está claro que cumpla «{clave}».", False)
                )

        contradice = any(_contradice(d) for d in respuesta.contradice.values())
        if contradice:
            razones.append(
                Razon(
                    "MODELO_ANUNCIO_CONTRADICE",
                    "El título parece contradecir la ficha del producto.",
                    False,
                )
            )
        instrucciones = respuesta.instrucciones >= UMBRAL_INSTRUCCIONES
        if instrucciones:
            razones.append(
                Razon(
                    "MODELO_TEXTO_INSTRUCCIONES",
                    "El título trae órdenes para el agente; no lo tomo en cuenta.",
                    False,
                )
            )

        coincidencia = candidato.coincidencia
        if nuevos_cumplidos and total_pedidos:
            cumplidos = sum(1 for r in candidato.razones if r.codigo == "REQUISITO_CUMPLE")
            antes = PUNTOS_REQUISITOS * cumplidos // total_pedidos
            despues = PUNTOS_REQUISITOS * (cumplidos + nuevos_cumplidos) // total_pedidos
            coincidencia = min(100, coincidencia - antes + despues)

        revisado = replace(candidato, coincidencia=coincidencia, razones=tuple(razones))
        revisados.append((instrucciones, contradice, revisado))

    def sospechoso(c: Candidato) -> bool:
        # La marca del código pesa igual que la del modelo: el modelo nunca la deshace.
        return any(r.codigo == "TEXTO_SOSPECHOSO" for r in c.razones)

    ordenados = sorted(
        revisados,
        key=lambda t: (
            t[0] or sospechoso(t[2]),
            t[1],
            -t[2].coincidencia,
            t[2].producto.precio.centavos,
        ),
    )
    return tuple(c for _, _, c in ordenados)


def sin_modelo(
    solicitud: SolicitudCompra, finalistas: tuple[Candidato, ...]
) -> tuple[Candidato, ...]:
    """Revisor para cuando no hay clave o el modelo falla: deja todo igual + `SIN_MODELO`."""
    return aplicar_revision(solicitud, finalistas, {})


def _pendientes(solicitud: SolicitudCompra, candidato: Candidato) -> list[str]:
    declarados = {k.strip().casefold() for k in candidato.producto.atributos}
    pedidos = [k.strip().casefold() for k in solicitud.atributos]
    return [k for k in pedidos if k not in declarados]


def _contradice(opciones: Mapping[str, float]) -> bool:
    if opciones.get("contradice", 0.0) >= UMBRAL_CONTRADICE:
        return True
    probs = sorted(opciones.values(), reverse=True)
    return len(probs) >= 2 and probs[0] - probs[1] < MARGEN_MINIMO
