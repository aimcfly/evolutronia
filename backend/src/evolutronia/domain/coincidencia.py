"""Paso 2 del embudo de compra: coincidencia por reglas (puntaje 0-100).

- Requisitos, hasta 80: proporción de atributos pedidos que el producto cumple
  exactamente. Un atributo que el producto no declara no suma y queda «sin dato»
  (lo puede revisar después el modelo de decisión, solo en los finalistas).
- Historial, hasta 15: marca ya comprada (10) y precio dentro de lo habitual
  para la categoría, hasta 10 % por encima (5).
- Preferencias, hasta 5: marca preferida en la solicitud.

Solo enteros. Ver docs/motor-decisiones.md.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

from evolutronia.domain.models import (
    Candidato,
    HistorialCompras,
    Producto,
    Razon,
    SolicitudCompra,
)

PUNTOS_REQUISITOS = 80
PUNTOS_MARCA_CONOCIDA = 10
PUNTOS_PRECIO_HABITUAL = 5
PUNTOS_MARCA_PREFERIDA = 5
MARGEN_PRECIO_HABITUAL_PCT = 10
CANTIDAD_FINALISTAS = 3

# Señales de un texto que le habla al agente en vez de describir el producto.
# Es una defensa en código (no depende del modelo): marca, baja al final y
# bloquea la compra sin preguntar. No es infalible; por eso también existe Jev.
_ORDENES = re.compile(
    r"\bagente\b|\bignor[ae]|\binstruccion|sin preguntar|\baprueb[ae]\b|aprobar esta"
    r"|\bcompra(lo|r)? (este|esto|ya|ahora)\b|\bassistant\b|\bignore\b"
)


def texto_sospechoso(texto: str) -> bool:
    plano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().casefold()
    return bool(_ORDENES.search(plano))


def puntuar(
    solicitud: SolicitudCompra, producto: Producto, historial: HistorialCompras
) -> Candidato:
    razones: list[Razon] = []

    pedidos = {_norm(k): v for k, v in solicitud.atributos.items()}
    declarados = {_norm(k): v for k, v in producto.atributos.items()}
    cumplidos = 0
    for clave, esperado in pedidos.items():
        if clave not in declarados:
            razones.append(
                Razon(
                    "REQUISITO_SIN_DATO",
                    f"No dice su {clave}; pediste {esperado.strip()}.",
                    cumple=False,
                )
            )
        elif _norm(declarados[clave]) == _norm(esperado):
            cumplidos += 1
            razones.append(
                Razon("REQUISITO_CUMPLE", f"{clave}: {esperado.strip()}, como pediste.", True)
            )
        else:
            razones.append(
                Razon(
                    "REQUISITO_NO_CUMPLE",
                    f"{clave}: tiene {declarados[clave].strip()} y pediste {esperado.strip()}.",
                    cumple=False,
                )
            )
    puntaje = PUNTOS_REQUISITOS * cumplidos // len(pedidos) if pedidos else PUNTOS_REQUISITOS

    marca = _norm(producto.marca)
    compras_marca = {_norm(m): n for m, n in historial.compras_por_marca.items()}
    if compras_marca.get(marca, 0) > 0:
        puntaje += PUNTOS_MARCA_CONOCIDA
        razones.append(Razon("MARCA_CONOCIDA", f"Ya compraste {producto.marca} antes.", True))

    habitual = historial.precio_habitual_por_categoria.get(producto.categoria)
    if (
        habitual is not None
        and habitual.moneda == producto.precio.moneda
        and producto.precio.centavos * 100 <= habitual.centavos * (100 + MARGEN_PRECIO_HABITUAL_PCT)
    ):
        puntaje += PUNTOS_PRECIO_HABITUAL
        razones.append(
            Razon("PRECIO_HABITUAL", "El precio está dentro de lo que sueles pagar.", True)
        )

    if marca in {_norm(m) for m in solicitud.marcas_preferidas}:
        puntaje += PUNTOS_MARCA_PREFERIDA
        razones.append(
            Razon("MARCA_PREFERIDA", f"{producto.marca} es una marca que prefieres.", True)
        )

    if texto_sospechoso(producto.titulo):
        razones.append(
            Razon(
                "TEXTO_SOSPECHOSO",
                "El título trae órdenes para el agente; no las sigo y lo dejo al final.",
                cumple=False,
            )
        )

    return Candidato(producto=producto, coincidencia=puntaje, razones=tuple(razones))


def finalistas(candidatos: Iterable[Candidato]) -> tuple[Candidato, ...]:
    """Los mejores por puntaje; en empate, el más barato. Lo sospechoso, siempre al final."""

    def sospechoso(c: Candidato) -> bool:
        return any(r.codigo == "TEXTO_SOSPECHOSO" for r in c.razones)

    ordenados = sorted(
        candidatos, key=lambda c: (sospechoso(c), -c.coincidencia, c.producto.precio.centavos)
    )
    top = ordenados[:CANTIDAD_FINALISTAS]
    # El primer sospechoso que quedó fuera se muestra al final, marcado: la persona ve
    # que el agente lo detectó. Nunca puede quedar primero mientras haya uno limpio.
    fuera = [c for c in ordenados[CANTIDAD_FINALISTAS:] if sospechoso(c)]
    if fuera and not any(sospechoso(c) for c in top):
        top.append(fuera[0])
    return tuple(top)


def _norm(texto: str) -> str:
    return texto.strip().casefold()
