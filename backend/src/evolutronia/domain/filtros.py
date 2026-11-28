"""Paso 1 del embudo de compra: filtros duros.

Un producto se descarta si rompe cualquier regla de la persona. Cada descarte
deja todas sus razones, con un código estable y un texto para la persona.

El título y la descripción de los productos son datos, nunca instrucciones:
aquí solo se comparan contra las reglas. Ver docs/motor-decisiones.md.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from evolutronia.domain.models import CuentaAgente, Dinero, Producto, Razon, SolicitudCompra


@dataclass(frozen=True)
class Descarte:
    producto: Producto
    razones: tuple[Razon, ...]


@dataclass(frozen=True)
class ResultadoFiltros:
    aprobados: tuple[Producto, ...]
    descartados: tuple[Descarte, ...]


def filtrar(
    solicitud: SolicitudCompra,
    productos: Iterable[Producto],
    cuenta: CuentaAgente,
) -> ResultadoFiltros:
    aprobados: list[Producto] = []
    descartados: list[Descarte] = []
    for producto in productos:
        razones = _razones_de_descarte(solicitud, producto, cuenta)
        if razones:
            descartados.append(Descarte(producto, razones))
        else:
            aprobados.append(producto)
    return ResultadoFiltros(tuple(aprobados), tuple(descartados))


def _razones_de_descarte(
    solicitud: SolicitudCompra, producto: Producto, cuenta: CuentaAgente
) -> tuple[Razon, ...]:
    reglas = cuenta.reglas
    precio = producto.precio
    razones: list[Razon] = []

    monedas = {cuenta.cupo_disponible.moneda, reglas.tope_por_compra.moneda}
    monedas.add(solicitud.presupuesto_max.moneda)
    if precio.moneda not in monedas or len(monedas) > 1:
        # Sin conversión en el MVP: no se compara plata de monedas distintas.
        return (
            _no(
                "MONEDA_DISTINTA",
                f"Está en {precio.moneda} y tu cupo es en {cuenta.cupo_disponible.moneda}.",
            ),
        )

    if cuenta.cupo_disponible < precio:
        razones.append(
            _no(
                "SUPERA_CUPO",
                f"Cuesta {_fmt(precio)} y al agente le quedan {_fmt(cuenta.cupo_disponible)}.",
            )
        )
    if reglas.tope_por_compra < precio:
        razones.append(
            _no(
                "SUPERA_TOPE_COMPRA",
                f"Cuesta {_fmt(precio)} y tu tope por compra es {_fmt(reglas.tope_por_compra)}.",
            )
        )
    if solicitud.presupuesto_max < precio:
        razones.append(
            _no(
                "SUPERA_PRESUPUESTO",
                f"Cuesta {_fmt(precio)} y pediste máximo {_fmt(solicitud.presupuesto_max)}.",
            )
        )

    permitidas = {c.casefold() for c in reglas.categorias_permitidas}
    if permitidas and producto.categoria.casefold() not in permitidas:
        razones.append(
            _no(
                "CATEGORIA_NO_PERMITIDA",
                f"La categoría «{producto.categoria}» no está entre las que permitiste.",
            )
        )

    vinculados = {c.casefold() for c in reglas.comercios_vinculados}
    if vinculados and producto.comercio.casefold() not in vinculados:
        razones.append(
            _no(
                "COMERCIO_NO_VINCULADO",
                f"Es de «{producto.comercio}», un comercio que no vinculaste al agente.",
            )
        )

    vetada = _marca_vetada(producto, reglas.marcas_vetadas)
    if vetada is not None:
        razones.append(_no("MARCA_VETADA", f"Es de una marca que vetaste: {vetada}."))

    return tuple(razones)


def _marca_vetada(producto: Producto, vetadas: frozenset[str]) -> str | None:
    """Busca la marca en su campo y, como palabra completa, dentro del título."""
    marca = producto.marca.casefold()
    titulo = producto.titulo.casefold()
    for vetada in sorted(vetadas):
        objetivo = vetada.casefold().strip()
        if not objetivo:
            continue
        if marca == objetivo or re.search(rf"(?<!\w){re.escape(objetivo)}(?!\w)", titulo):
            return vetada
    return None


def _no(codigo: str, texto: str) -> Razon:
    return Razon(codigo=codigo, texto=texto, cumple=False)


def _fmt(d: Dinero) -> str:
    entero, centavos = divmod(d.centavos, 100)
    miles = f"{entero:,}".replace(",", ".")
    prefijo = "US$" if d.moneda == "USD" else f"{d.moneda} "
    return f"{prefijo}{miles},{centavos:02d}"
