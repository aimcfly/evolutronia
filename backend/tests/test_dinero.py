import pytest

from evolutronia.domain.models import Dinero


def test_suma_y_resta_en_centavos() -> None:
    assert Dinero(10000) - Dinero(3905) == Dinero(6095)
    assert Dinero(150) + Dinero(50) == Dinero(200)


def test_compara_montos_de_la_misma_moneda() -> None:
    assert Dinero(3905) <= Dinero(4000)
    assert not Dinero(4001) <= Dinero(4000)


def test_no_mezcla_monedas_sin_convertir() -> None:
    with pytest.raises(ValueError, match="sin convertir"):
        _ = Dinero(100, "USD") + Dinero(100, "ARS")


def test_rechaza_montos_con_decimales() -> None:
    with pytest.raises(TypeError):
        Dinero(39.05)  # type: ignore[arg-type]
