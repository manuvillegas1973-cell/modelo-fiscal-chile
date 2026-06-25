"""Tests de calibración contra literatura y línea base IFP 4T25.

Todos los valores de referencia provienen de:
- DIPRES, IFP 4T25 (febrero 2026)
- Comisión Marfán (2023)
- Jorratt (2024), SII
- Fornero, Guerra-Salas y Pérez (2019), BCCh
"""

from modelo import parametros as P
from modelo.politicas import (
    EscenarioPolitica,
    PoliticaGasto,
    PoliticaTributaria,
)
from modelo.proyeccion import linea_base, simular

# ---------------------------------------------------------------------------
# Test 1: Línea base año 1 = IFP 4T25
# ---------------------------------------------------------------------------

def test_linea_base_pib_nominal_anio1() -> None:
    """Sin políticas, el PIB nominal año 1 debe ser coherente con IFP 4T25.

    Referencia: DIPRES IFP 4T25 — PIB nominal 2026 = $353,3 bn.
    """
    lb = linea_base(anios=1)
    p = lb.anios[0]
    # El año 1 proyectado está en 2026, refleja el crecimiento nominal del año
    # Tolerancia: ±5% del valor base (el modelo proyecta desde el inicio del año)
    assert abs(p.pib_nominal - P.PIB_NOMINAL_2026) / P.PIB_NOMINAL_2026 < 0.05


def test_linea_base_gasto_pib_anio1() -> None:
    """Gasto ≈ 23,8% PIB en línea base.

    Referencia: DIPRES IFP 4T25.
    """
    lb = linea_base(anios=1)
    p = lb.anios[0]
    gasto_pib = p.gasto / p.pib_nominal * 100.0
    assert abs(gasto_pib - 23.8) < 3.0  # ±3pp de tolerancia (gasto incluye intereses)


def test_linea_base_ingresos_pib_anio1() -> None:
    """Ingresos ≈ 22% PIB en línea base.

    Referencia: DIPRES IFP 4T25.
    """
    lb = linea_base(anios=1)
    p = lb.anios[0]
    ingresos_pib = p.recaudacion / p.pib_nominal * 100.0
    assert abs(ingresos_pib - 22.0) < 2.0  # ±2pp de tolerancia


def test_linea_base_deuda_pib_anio1() -> None:
    """Deuda ≈ 43,2% PIB en línea base.

    Referencia: DIPRES IFP 4T25.
    """
    lb = linea_base(anios=1)
    p = lb.anios[0]
    assert abs(p.deuda_pib - 43.2) < 3.0  # ±3pp de tolerancia


# ---------------------------------------------------------------------------
# Test 2: Rebaja IDPC 4pp → +2,6% PIB acumulado a 10 años (Comisión Marfán)
# ---------------------------------------------------------------------------

def test_rebaja_idpc_4pp_pib_acumulado_10a() -> None:
    """Rebaja IDPC de 27% a 23% → +2,6% PIB acumulado a 10 años.

    Referencia: Comisión Marfán (2023). Tolerancia ±0,5pp.
    """
    escenario = EscenarioPolitica(
        nombre="Rebaja IDPC 4pp",
        tributaria=PoliticaTributaria(tasa_idpc=0.23),
    )
    lb = linea_base(anios=10)
    sim = simular(escenario, anios=10)

    pib_base_acum = sum(p.pib_real_var for p in lb.anios)
    pib_sim_acum = sum(p.pib_real_var for p in sim.anios)
    delta_acumulado = pib_sim_acum - pib_base_acum

    # La Comisión Marfán estima +2,6pp acumulados de PIB
    assert abs(delta_acumulado - 2.6) <= 0.5, (
        f"Δ PIB acumulado = {delta_acumulado:.2f}pp, esperado ≈ 2,6pp ±0,5pp"
    )


# ---------------------------------------------------------------------------
# Test 3: IVA +1pp → +$1,6 bn recaudación primer año (tolerancia ±10%)
# ---------------------------------------------------------------------------

def test_iva_1pp_recaudacion_primer_anio() -> None:
    """Subir IVA 1pp → +$1,6 billones en recaudación el primer año.

    Referencia: especificación técnica sec. 3.3; Hacienda 2026.
    Tolerancia: ±10%.
    """
    base = linea_base(anios=2)
    escenario = EscenarioPolitica(
        nombre="IVA +1pp",
        tributaria=PoliticaTributaria(tasa_iva=0.20),
    )
    sim = simular(escenario, anios=2)

    # El efecto de tasa entra desde t+1 (año 2 del escenario)
    delta_rec = sim.anios[1].recaudacion - base.anios[1].recaudacion
    assert abs(delta_rec - 1.6) <= 0.16, (
        f"Δ recaudación IVA = {delta_rec:.2f} bn, esperado ≈ 1,6 bn ±10%"
    )


# ---------------------------------------------------------------------------
# Test 4: Cierre total de brecha → +6,5% PIB recaudación (Jorratt 2024)
# ---------------------------------------------------------------------------

def test_cierre_total_brecha_recaudacion() -> None:
    """Cierre completo de brecha IVA + IDPC → +6,5% PIB en recaudación.

    Referencia: Jorratt (2024), SII.
    Tolerancia: ±0,5pp.
    """
    base = linea_base(anios=1)
    escenario = EscenarioPolitica(
        nombre="Cierre total brecha",
        tributaria=PoliticaTributaria(
            cierre_brecha_iva=1.0,
            cierre_brecha_idpc=1.0,
        ),
    )
    sim = simular(escenario, anios=1)

    delta_rec = sim.anios[0].recaudacion - base.anios[0].recaudacion
    pib = sim.anios[0].pib_nominal
    delta_rec_pib = delta_rec / pib * 100.0

    assert abs(delta_rec_pib - 6.5) <= 0.5, (
        f"Δ recaudación / PIB = {delta_rec_pib:.2f}%, esperado ≈ 6,5% ±0,5pp"
    )


# ---------------------------------------------------------------------------
# Test 5: Inversión pública +1% PIB → ΔPIB ≈ +2% año 1 (Fornero et al.)
# ---------------------------------------------------------------------------

def test_inversion_publica_1pct_pib_multiplicador() -> None:
    """Aumento inversión pública 1% PIB → ΔPIB ≈ +2% en año 1.

    Referencia: Fornero, Guerra-Salas y Pérez (2019), BCCh. Tolerancia ±0,3pp.
    """
    base = linea_base(anios=1)
    escenario = EscenarioPolitica(
        nombre="Inversión pública +1% PIB",
        gasto=PoliticaGasto(delta_inversion_publica_pib=0.01),
    )
    sim = simular(escenario, anios=1)

    delta_pib = sim.anios[0].pib_real_var - base.anios[0].pib_real_var

    assert abs(delta_pib - 2.0) <= 0.3, (
        f"ΔPIB año 1 = {delta_pib:.2f}pp, esperado ≈ 2,0pp ±0,3pp"
    )
