"""Tests de sanidad de los parámetros base."""

from modelo import parametros as P


def test_pib_nominal_2026() -> None:
    assert P.PIB_NOMINAL_2026 == 353.3


def test_gasto_coherente_con_pib() -> None:
    # Tolerancia amplia: los % del PIB en el IFP son redondeados a 1 decimal
    ratio = P.GASTO_TOTAL_2026 / P.PIB_NOMINAL_2026
    assert abs(ratio - P.GASTO_PIB_2026) < 0.01


def test_ingresos_coherentes_con_pib() -> None:
    ratio = P.INGRESOS_EFECTIVOS_2026 / P.PIB_NOMINAL_2026
    assert abs(ratio - P.INGRESOS_PIB_2026) < 0.01


def test_deficit_coherente() -> None:
    deficit = (P.GASTO_TOTAL_2026 - P.INGRESOS_EFECTIVOS_2026) / P.PIB_NOMINAL_2026
    assert abs(deficit - P.DEFICIT_EFECTIVO_2026) < 0.002


def test_deuda_coherente() -> None:
    ratio = P.DEUDA_NOMINAL_2026 / P.PIB_NOMINAL_2026
    assert abs(ratio - P.DEUDA_PIB_2026) < 0.002


def test_brecha_total_suma() -> None:
    suma = P.BRECHA_IVA_PIB + P.BRECHA_IDPC_PIB
    assert abs(suma - P.BRECHA_TOTAL_PIB) < 0.001


def test_multiplicadores_positivos() -> None:
    assert P.MULT_CONSUMO_GOB > 0
    assert P.MULT_INVERSION_PUB > 0
    assert P.MULT_TRANSFERENCIAS > 0


def test_elasticidades_positivas() -> None:
    assert P.ELAS_IVA_PIB_DIPRES > 0
    assert P.ELAS_RENTA_PIB_DIPRES > 0
