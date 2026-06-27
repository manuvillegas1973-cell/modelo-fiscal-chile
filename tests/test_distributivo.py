"""Tests del módulo distributivo (Fase 6)."""

from __future__ import annotations

import numpy as np
import pytest

from modelo.distributivo.incidencia import calcular_impacto
from modelo.distributivo.parametros import (
    GINI_BASE,
    INCIDENCIA_IVA,
    INCIDENCIA_IDPC,
    INCIDENCIA_TRANSFERENCIAS,
    PARTICIPACION_INGRESO,
)
from modelo.politicas import EscenarioPolitica, PoliticaGasto, PoliticaTributaria


# ---------------------------------------------------------------------------
# Tests de parámetros
# ---------------------------------------------------------------------------

def test_incidencias_suman_uno() -> None:
    """Cada vector de incidencia debe sumar 1 (100% de la recaudación/gasto)."""
    assert abs(INCIDENCIA_IVA.sum() - 1.0) < 1e-6
    assert abs(INCIDENCIA_IDPC.sum() - 1.0) < 1e-6
    assert abs(INCIDENCIA_TRANSFERENCIAS.sum() - 1.0) < 1e-6


def test_participacion_ingreso_suma_uno() -> None:
    assert abs(PARTICIPACION_INGRESO.sum() - 1.0) < 1e-6


def test_iva_regresivo() -> None:
    """IVA debe ser regresivo: Q1 soporta más en proporción a su ingreso."""
    carga_relativa = INCIDENCIA_IVA / PARTICIPACION_INGRESO
    # Q1 debe tener mayor carga relativa que Q5
    assert carga_relativa[0] > carga_relativa[4]


def test_idpc_progresivo() -> None:
    """IDPC concentrado en Q5 (accionistas)."""
    assert INCIDENCIA_IDPC[4] > 0.80


def test_gini_base_rango() -> None:
    """Gini de Chile 2022 debe estar en rango razonable."""
    assert 0.45 < GINI_BASE < 0.60


# ---------------------------------------------------------------------------
# Tests de incidencia — línea base (sin política)
# ---------------------------------------------------------------------------

def test_sin_politica_impacto_cero() -> None:
    """Con escenario neutral, el impacto en todos los quintiles es ~0."""
    resultado = calcular_impacto(EscenarioPolitica())
    for q in resultado.quintiles:
        assert abs(q.delta_ingreso_disponible_pct) < 1e-6


def test_sin_politica_gini_invariante() -> None:
    resultado = calcular_impacto(EscenarioPolitica())
    assert abs(resultado.delta_gini) < 1e-6
    assert abs(resultado.gini_escenario - GINI_BASE) < 1e-6


# ---------------------------------------------------------------------------
# Tests de IVA — efecto regresivo
# ---------------------------------------------------------------------------

def test_iva_alto_reduce_ingreso_todos() -> None:
    """Subir IVA reduce ingreso disponible en todos los quintiles."""
    esc = EscenarioPolitica(tributaria=PoliticaTributaria(tasa_iva=0.21))
    resultado = calcular_impacto(esc)
    for q in resultado.quintiles:
        assert q.delta_ingreso_disponible_pct < 0


def test_iva_alto_mas_regresivo_q1() -> None:
    """Subir IVA golpea proporcionalmente más a Q1 que a Q5."""
    esc = EscenarioPolitica(tributaria=PoliticaTributaria(tasa_iva=0.21))
    resultado = calcular_impacto(esc)
    # Q1 pierde mayor % de ingreso que Q5 (IVA es regresivo)
    assert resultado.quintiles[0].delta_ingreso_disponible_pct < resultado.quintiles[4].delta_ingreso_disponible_pct


def test_iva_alto_aumenta_gini() -> None:
    """IVA más alto aumenta desigualdad (Gini sube)."""
    esc = EscenarioPolitica(tributaria=PoliticaTributaria(tasa_iva=0.21))
    resultado = calcular_impacto(esc)
    assert resultado.delta_gini > 0
    assert not resultado.es_progresivo


# ---------------------------------------------------------------------------
# Tests de transferencias — efecto progresivo
# ---------------------------------------------------------------------------

def test_transferencias_aumentan_ingreso_q1() -> None:
    """Más transferencias benefician a Q1."""
    esc = EscenarioPolitica(gasto=PoliticaGasto(delta_transferencias_pib=0.01))
    resultado = calcular_impacto(esc)
    assert resultado.quintiles[0].delta_ingreso_disponible_pct > 0


def test_transferencias_mas_progresivas_q1_vs_q5() -> None:
    """Transferencias benefician proporcionalmente más a Q1 que a Q5."""
    esc = EscenarioPolitica(gasto=PoliticaGasto(delta_transferencias_pib=0.01))
    resultado = calcular_impacto(esc)
    assert resultado.quintiles[0].delta_ingreso_disponible_pct > resultado.quintiles[4].delta_ingreso_disponible_pct


def test_transferencias_reducen_gini() -> None:
    """Más transferencias reducen desigualdad."""
    esc = EscenarioPolitica(gasto=PoliticaGasto(delta_transferencias_pib=0.01))
    resultado = calcular_impacto(esc)
    assert resultado.delta_gini < 0
    assert resultado.es_progresivo


# ---------------------------------------------------------------------------
# Tests de IDPC — efecto en Q5
# ---------------------------------------------------------------------------

def test_idpc_bajo_beneficia_q5() -> None:
    """Bajar IDPC (reducir carga) beneficia principalmente a Q5."""
    esc = EscenarioPolitica(tributaria=PoliticaTributaria(tasa_idpc=0.20))
    resultado = calcular_impacto(esc)
    # Q5 gana más en términos absolutos (menos carga IDPC)
    delta_abs = [q.delta_ingreso_disponible_abs for q in resultado.quintiles]
    assert delta_abs[4] == max(delta_abs)


def test_resultado_tiene_5_quintiles() -> None:
    resultado = calcular_impacto(EscenarioPolitica())
    assert len(resultado.quintiles) == 5
    for i, q in enumerate(resultado.quintiles):
        assert q.quintil == i + 1


def test_quintil_mas_beneficiado_con_transferencias() -> None:
    """Con transferencias, Q1 debe ser el más beneficiado."""
    esc = EscenarioPolitica(gasto=PoliticaGasto(delta_transferencias_pib=0.02))
    resultado = calcular_impacto(esc)
    assert resultado.quintil_mas_beneficiado == 1
