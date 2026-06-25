"""Tests unitarios de las ecuaciones del modelo."""

from modelo import ecuaciones as E
from modelo import parametros as P


def test_crec_tendencial_base() -> None:
    """Sin reformas, el crecimiento tendencial debe ser cercano al valor base."""
    crec = E.crec_pib_tendencial(
        delta_ptf=P.CREC_PTF_TENDENCIAL,
        delta_participacion_laboral=0.0,
    )
    assert abs(crec - P.CREC_PTF_TENDENCIAL) < 1e-10


def test_multiplicador_pico_año_0() -> None:
    """En el año del shock, el multiplicador es máximo."""
    shock = E.shock_multiplicador_fiscal(
        delta_consumo_gob_pib=0.0,
        delta_inversion_publica_pib=0.01,
        delta_transferencias_pib=0.0,
        anio_del_shock=2026,
        anio_actual=2026,
    )
    assert abs(shock - P.MULT_INVERSION_PUB * 0.01) < 1e-10


def test_multiplicador_cero_despues_de_decay() -> None:
    """Después de DECAY_MULT_ANIOS, el multiplicador cae a cero."""
    shock = E.shock_multiplicador_fiscal(
        delta_consumo_gob_pib=0.01,
        delta_inversion_publica_pib=0.0,
        delta_transferencias_pib=0.0,
        anio_del_shock=2026,
        anio_actual=2026 + P.DECAY_MULT_ANIOS,
    )
    assert shock == 0.0


def test_multiplicador_cero_antes_del_shock() -> None:
    shock = E.shock_multiplicador_fiscal(
        delta_consumo_gob_pib=0.01,
        delta_inversion_publica_pib=0.0,
        delta_transferencias_pib=0.0,
        anio_del_shock=2026,
        anio_actual=2025,
    )
    assert shock == 0.0


def test_delta_recaudacion_iva_positivo() -> None:
    """Subir IVA 1pp debe aumentar la recaudación."""
    delta = E.delta_recaudacion_tasa_iva(1.0)
    assert delta > 0


def test_delta_recaudacion_idpc_negativo_si_baja_tasa() -> None:
    """Bajar IDPC debe reducir recaudación estática."""
    delta = E.delta_recaudacion_tasa_idpc_v2(-4.0, P.PIB_NOMINAL_2026)
    assert delta < 0


def test_cierre_brecha_total() -> None:
    """Cierre total de la brecha debe dar 6,5% del PIB en recaudación adicional."""
    delta = E.delta_recaudacion_cierre_brecha(1.0, 1.0, P.PIB_NOMINAL_2026)
    assert abs(delta / P.PIB_NOMINAL_2026 - P.BRECHA_TOTAL_PIB) < 0.001


def test_inversion_privada_sin_cambio() -> None:
    """Sin cambio de tasa, la variación de inversión es 0."""
    delta = E.delta_inversion_privada(P.TASA_IDPC, P.TASA_IDPC)
    assert delta == 0.0


def test_inversion_privada_sube_si_baja_idpc() -> None:
    """Bajar IDPC debe aumentar inversión privada."""
    delta = E.delta_inversion_privada(P.TASA_IDPC - 0.04, P.TASA_IDPC)
    assert delta > 0


def test_brecha_producto_cero() -> None:
    """Si PIB efectivo = tendencial, brecha = 0."""
    gap = E.brecha_producto(100.0, 100.0)
    assert gap == 0.0


def test_inflacion_sube_con_brecha_positiva() -> None:
    """Brecha positiva (economía caliente) → inflación sobre expectativa."""
    pi = E.inflacion(0.03, 0.02)
    assert pi > 0.03


def test_nueva_deuda_crece_con_deficit() -> None:
    deuda = E.nueva_deuda(100.0, 30.0, 20.0, 5.0)
    assert deuda > 100.0
