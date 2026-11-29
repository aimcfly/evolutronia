"""Resumen del mes en frases simples, con cifras exactas."""

from evolutronia.domain.mapa import Actor, Entrada, Gasto, mapa_de_la_plata
from evolutronia.domain.models import Dinero, Razon
from evolutronia.domain.resumen import resumir_mes


def usd(c: int) -> Dinero:
    return Dinero(c)


def test_mes_vacio() -> None:
    assert resumir_mes(mapa_de_la_plata([], {}, [])) == ("Este mes todavía no entró plata.",)


def test_mes_completo_en_cuatro_frases() -> None:
    m = mapa_de_la_plata(
        [Entrada("PayPal", usd(100_000)), Entrada("Wise", usd(80_000))],
        {"alquiler": usd(50_000), "impuestos": usd(27_000), "agente:a": usd(18_000)},
        [
            Gasto("agente:a", "Cargador", usd(3_905), Actor.AGENTE_CON_APROBACION),
            Gasto("agente:a", "Componentes", usd(1_840), Actor.AGENTE_AUTORIZACION_PREVIA),
        ],
    )
    alerta = Razon("COBRO_DUPLICADO", "Suscripción te cobró lo mismo dos veces.", False)

    frases = resumir_mes(m, [alerta])

    assert frases[0] == "Este mes entraron US$ 1.800,00 desde 2 fuentes."
    assert frases[1] == "Antes de gastar, apartaste US$ 770,00 para tus obligaciones."
    assert "US$ 57,45 de su cupo de US$ 180,00 en 2 compras" in frases[2]
    assert "1 aprobadas por ti y 1 con autorización previa" in frases[2]
    assert frases[3].startswith("Te avisó de 1 cobro raro")
