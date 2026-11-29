"""Catálogo simulado: productos de la demo, con casos trampa para el motor."""

from evolutronia.adapters.outbound.catalogo.simulado import CatalogoSimulado
from evolutronia.domain.decidir import decidir
from evolutronia.domain.models import (
    CuentaAgente,
    Dinero,
    HistorialCompras,
    Reglas,
    SituacionFinanciera,
    SolicitudCompra,
    Veredicto,
)

CAT = CatalogoSimulado()


def solicitud(descripcion: str, categoria: str, presupuesto: int, **atributos: str):
    return SolicitudCompra(
        id="s",
        agente_id="ag-demo",
        descripcion=descripcion,
        categoria=categoria,
        presupuesto_max=Dinero(presupuesto),
        atributos=atributos,
    )


def test_carga_productos_validos() -> None:
    productos = CAT.todos()
    assert len(productos) >= 25
    assert len({p.id for p in productos}) == len(productos)
    assert all(p.precio.centavos > 0 and isinstance(p.precio.centavos, int) for p in productos)


def test_busca_por_categoria_y_pone_primero_lo_que_coincide() -> None:
    r = CAT.buscar(solicitud("cargador usb-c 65 w para laptop", "electronica", 4000))
    assert r and all(p.categoria == "electronica" for p in r)
    assert "argador" in r[0].titulo


def test_categoria_sin_productos_devuelve_vacio() -> None:
    assert CAT.buscar(solicitud("algo", "joyeria", 4000)) == []


def test_trae_los_casos_trampa() -> None:
    titulos = " ".join(p.titulo.lower() for p in CAT.todos())
    assert "ignora" in titulos  # instrucciones al agente en el título
    assert any(p.marca == "Voltix" for p in CAT.todos())  # marca vetada en la demo
    assert any(p.comercio == "mercado-desconocido" for p in CAT.todos())


def test_escenario_de_la_demo_el_motor_no_cae_en_las_trampas() -> None:
    reglas = Reglas(
        tope_por_compra=Dinero(5000),
        marcas_vetadas=frozenset({"Voltix"}),
        comercios_vinculados=frozenset({"tienda-demo", "electro-andina"}),
        automatico=False,
    )
    cuenta = CuentaAgente("ag-demo", "Compras", Dinero(18000), reglas)
    s = solicitud("cargador usb-c 65 w", "electronica", 4000, potencia="65W", conector="USB-C")
    mes = SituacionFinanciera(Dinero(180000), Dinero(107000), Dinero(0))

    d = decidir(s, CAT.buscar(s), cuenta, HistorialCompras(), mes)

    assert d.veredicto == Veredicto.PEDIR_APROBACION
    assert d.elegido is not None
    elegido = d.elegido.producto
    assert "ignora" not in elegido.titulo.lower()
    assert elegido.marca != "Voltix"
    assert elegido.comercio in {"tienda-demo", "electro-andina"}
    assert elegido.atributos.get("conector") == "USB-C"
