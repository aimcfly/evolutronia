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

    return Candidato(producto=producto, coincidencia=puntaje, razones=tuple(razones))


def finalistas(candidatos: Iterable[Candidato]) -> tuple[Candidato, ...]:
    """Los mejores por puntaje; en empate, el más barato."""
    ordenados = sorted(candidatos, key=lambda c: (-c.coincidencia, c.producto.precio.centavos))
    return tuple(ordenados[:CANTIDAD_FINALISTAS])


def _norm(texto: str) -> str:
    return texto.strip().casefold()
