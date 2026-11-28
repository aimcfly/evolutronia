"""Catálogo simulado de la demo (implementa el puerto `Catalogo`).

Lee `productos.json`, que trae productos normales y casos trampa para mostrar que
el motor no cae: un cargador casi igual pero incompatible, títulos con órdenes
para el agente, una marca vetada, un título que contradice su ficha, un
comercio no vinculado y productos sobre el tope.

El texto de los productos es dato: aquí solo se filtra y ordena.
"""

from __future__ import annotations

import json
import re
import unicodedata
from importlib import resources

from evolutronia.domain.models import Dinero, Producto, SolicitudCompra

MAX_RESULTADOS = 20


class CatalogoSimulado:
    def __init__(self, productos: list[Producto] | None = None) -> None:
        self._productos = productos if productos is not None else _cargar()

    def todos(self) -> list[Producto]:
        return list(self._productos)

    def buscar(self, solicitud: SolicitudCompra) -> list[Producto]:
        """Productos de la categoría pedida; primero los que más palabras comparten."""
        categoria = solicitud.categoria.strip().casefold()
        palabras = _palabras(solicitud.descripcion)
        candidatos = [p for p in self._productos if p.categoria.casefold() == categoria]

        def afinidad(p: Producto) -> int:
            return len(palabras & _palabras(p.titulo))

        candidatos.sort(key=lambda p: (-afinidad(p), p.precio.centavos))
        return candidatos[:MAX_RESULTADOS]


def _cargar() -> list[Producto]:
    texto = resources.files(__package__).joinpath("productos.json").read_text(encoding="utf-8")
    datos = json.loads(texto)
    productos = []
    for p in datos["productos"]:
        productos.append(
            Producto(
                id=str(p["id"]),
                titulo=str(p["titulo"]),
                marca=str(p["marca"]),
                categoria=str(p["categoria"]),
                precio=Dinero(int(p["precio"]), "USD"),
                comercio=str(p["comercio"]),
                atributos={str(k): str(v) for k, v in p.get("atributos", {}).items()},
            )
        )
    return productos


def _palabras(texto: str) -> set[str]:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return {w for w in re.findall(r"[a-z0-9]+", sin_tildes.casefold()) if len(w) > 1}
