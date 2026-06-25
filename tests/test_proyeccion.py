"""Tests del orquestador de proyección."""

from modelo.politicas import EscenarioPolitica, PoliticaGasto, PoliticaTributaria
from modelo.proyeccion import linea_base, simular


def test_proyeccion_devuelve_n_anios() -> None:
    lb = linea_base(anios=5)
    assert len(lb.anios) == 5


def test_proyeccion_anios_consecutivos() -> None:
    lb = linea_base(anios=5)
    for i, p in enumerate(lb.anios):
        assert p.anio == 2026 + i


def test_pib_nominal_crece_en_linea_base() -> None:
    lb = linea_base(anios=5)
    for i in range(1, len(lb.anios)):
        assert lb.anios[i].pib_nominal > lb.anios[i - 1].pib_nominal


def test_deuda_pib_coherente() -> None:
    lb = linea_base(anios=5)
    for p in lb.anios:
        # Deuda/PIB debe estar en rango razonable (20%–80%)
        assert 20.0 < p.deuda_pib < 80.0


def test_gasto_mayor_con_politica() -> None:
    base = linea_base(anios=3)
    escenario = EscenarioPolitica(
        nombre="Más gasto",
        gasto=PoliticaGasto(delta_consumo_gob_pib=0.01),
    )
    sim = simular(escenario, anios=3)
    for p_base, p_sim in zip(base.anios, sim.anios, strict=True):
        assert p_sim.gasto >= p_base.gasto


def test_recaudacion_mayor_con_iva_alto() -> None:
    base = linea_base(anios=3)
    escenario = EscenarioPolitica(
        nombre="IVA alto",
        tributaria=PoliticaTributaria(tasa_iva=0.21),
    )
    sim = simular(escenario, anios=3)
    # A partir del año 2 (índice 1), la recaudación debe ser mayor
    assert sim.anios[1].recaudacion > base.anios[1].recaudacion


def test_nombre_escenario_preservado() -> None:
    escenario = EscenarioPolitica(nombre="Mi escenario de prueba")
    resultado = simular(escenario, anios=2)
    assert resultado.nombre_escenario == "Mi escenario de prueba"
