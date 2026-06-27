"""Cálculo de incidencia distributiva por quintil.

Metodología (incidencia estándar de primer orden):
  Para cada instrumento fiscal i con cambio Δi (en billones CLP o pp PIB):
    impacto_q = Δrecaudacion_i × incidencia_i_q / ingreso_q

  donde:
    - Δrecaudacion_i  = cambio en recaudación/gasto del instrumento i (bn CLP)
    - incidencia_i_q  = fracción que soporta/recibe el quintil q
    - ingreso_q       = ingreso anual del quintil q (bn CLP)

  El Gini se aproxima mediante el índice de concentración:
    Gini_nuevo ≈ Gini_base + Σ_q [Δingreso_q × (2q/5 - 1)] / ingreso_total
"""

from __future__ import annotations

import numpy as np

from modelo import parametros as P
from modelo.politicas import EscenarioPolitica
from modelo.proyeccion import linea_base, simular

from . import parametros as D
from .resultados import ImpactoQuintil, ResultadoDistributivo

# Ingreso total anual por quintil (bn CLP, 2026)
# ingreso_mensual × 12 meses × n_hogares / 1e6 (miles CLP → bn CLP)
_INGRESO_ANUAL_Q: np.ndarray = (
    D.INGRESO_BASE_Q * 12 * D.N_HOGARES_Q / 1e9
)  # billones CLP/año por quintil

_INGRESO_TOTAL: float = float(_INGRESO_ANUAL_Q.sum())


def _delta_iva(delta_rec_iva: float) -> np.ndarray:
    """Impacto por quintil de un cambio en recaudación IVA (bn CLP).

    Negativo = mayor carga tributaria (reduce ingreso disponible).
    """
    return -delta_rec_iva * D.INCIDENCIA_IVA


def _delta_idpc(delta_rec_idpc: float) -> np.ndarray:
    """Impacto por quintil de un cambio en recaudación IDPC (bn CLP).

    Negativo = mayor carga tributaria.
    """
    return -delta_rec_idpc * D.INCIDENCIA_IDPC


def _delta_transferencias(delta_gasto_transf: float) -> np.ndarray:
    """Impacto por quintil de un cambio en transferencias (bn CLP).

    Positivo = más ingreso disponible.
    """
    return delta_gasto_transf * D.INCIDENCIA_TRANSFERENCIAS


def _delta_consumo_gob(delta_gasto_cons: float) -> np.ndarray:
    """Impacto por quintil de un cambio en consumo de gobierno (bn CLP).

    Valorado a precio de costo de los servicios (método DIPRES).
    """
    return delta_gasto_cons * D.INCIDENCIA_CONSUMO_GOB


def _delta_inversion(delta_inv: float) -> np.ndarray:
    """Impacto por quintil de un cambio en inversión pública (bn CLP)."""
    return delta_inv * D.INCIDENCIA_INVERSION_PUB


def _gini(ingreso_q: np.ndarray) -> float:
    """Calcula el coeficiente de Gini a partir de ingresos por quintil.

    Usa la curva de Lorenz discreta con regla del trapecio.
    Supone población igual en cada quintil (20% cada uno).
    """
    shares = ingreso_q / ingreso_q.sum()
    cum = np.concatenate([[0.0], np.cumsum(shares)])
    pop = np.linspace(0.0, 1.0, len(ingreso_q) + 1)
    lorenz = float(np.trapezoid(cum, pop))
    return 1.0 - 2.0 * lorenz


def _approx_gini(delta_ingreso_q: np.ndarray) -> float:
    """Cambio en Gini al modificar el ingreso por quintil en delta_ingreso_q (bn CLP)."""
    g_base  = _gini(_INGRESO_ANUAL_Q)
    g_nuevo = _gini(_INGRESO_ANUAL_Q + delta_ingreso_q)
    return g_nuevo - g_base


def calcular_impacto(
    escenario: EscenarioPolitica,
    horizonte: int = 1,
) -> ResultadoDistributivo:
    """Calcula el impacto distributivo de un escenario de política.

    Compara el primer año del escenario vs línea base y calcula el cambio
    en ingreso disponible por quintil.

    Parameters
    ----------
    escenario:
        Escenario de política a evaluar.
    horizonte:
        Año del horizonte a evaluar (1 = impacto primer año).
    """
    lb  = linea_base(anios=horizonte)
    sim = simular(escenario, anios=horizonte)

    anio_lb  = lb.anios[horizonte - 1]
    anio_sim = sim.anios[horizonte - 1]

    pib_bn = anio_lb.pib_nominal  # PIB nominal bn CLP (referencia)

    # ── Cambios en recaudación por instrumento ───────────────────────────────
    # IVA: DELTA_T_IVA_POR_PP está en bn CLP/pp (no como fracción de PIB)
    delta_t_iva = escenario.tributaria.tasa_iva - 0.19
    delta_cierre_iva = escenario.tributaria.cierre_brecha_iva
    delta_rec_iva = (
        delta_t_iva / 0.01 * P.DELTA_T_IVA_POR_PP          # bn CLP
        + delta_cierre_iva * P.BRECHA_IVA_PIB * pib_bn      # bn CLP
    )

    # IDPC: DELTA_T_IDPC_POR_PP está en fracción de PIB por pp
    delta_t_idpc = 0.27 - escenario.tributaria.tasa_idpc  # baja tasa → menos rec
    delta_cierre_idpc = escenario.tributaria.cierre_brecha_idpc
    delta_rec_idpc = (
        -delta_t_idpc / 0.01 * P.DELTA_T_IDPC_POR_PP * pib_bn   # bn CLP
        + delta_cierre_idpc * P.BRECHA_IDPC_PIB * pib_bn          # bn CLP
    )

    # Gasto: cambios en transferencias e inversión/consumo de gobierno (bn CLP)
    delta_transf   = escenario.gasto.delta_transferencias_pib * pib_bn
    delta_cons_gob = escenario.gasto.delta_consumo_gob_pib    * pib_bn
    delta_inv_pub  = escenario.gasto.delta_inversion_publica_pib * pib_bn

    # ── Impacto por quintil (bn CLP/año) ────────────────────────────────────
    imp_iva    = _delta_iva(delta_rec_iva)
    imp_idpc   = _delta_idpc(delta_rec_idpc)
    imp_transf = _delta_transferencias(delta_transf)
    imp_cons   = _delta_consumo_gob(delta_cons_gob)
    imp_inv    = _delta_inversion(delta_inv_pub)

    delta_total = imp_iva + imp_idpc + imp_transf + imp_cons + imp_inv

    # ── Cambio % en ingreso disponible por quintil ───────────────────────────
    delta_pct = delta_total / _INGRESO_ANUAL_Q * 100  # porcentaje

    # Cambio absoluto mensual per cápita (miles CLP)
    delta_abs = (
        delta_total * 1e9          # bn CLP → CLP
        / D.N_HOGARES_Q            # CLP/hogar/año
        / D.PERSONAS_HOGAR_Q       # CLP/persona/año
        / 12                       # CLP/persona/mes
        / 1_000                    # → miles CLP/persona/mes
    )

    # ── Gini ─────────────────────────────────────────────────────────────────
    delta_gini   = _approx_gini(delta_total)
    gini_escenario = D.GINI_BASE + delta_gini

    # ── Construir resultado ──────────────────────────────────────────────────
    quintiles = [
        ImpactoQuintil(
            quintil=q + 1,
            delta_ingreso_disponible_pct=float(delta_pct[q]),
            delta_ingreso_disponible_abs=float(delta_abs[q]),
            contribucion_iva=float(imp_iva[q]),
            contribucion_idpc=float(imp_idpc[q]),
            contribucion_transferencias=float(imp_transf[q]),
            contribucion_consumo_gob=float(imp_cons[q]),
            contribucion_inversion=float(imp_inv[q]),
        )
        for q in range(5)
    ]

    idx_max = int(np.argmax(delta_pct))
    idx_min = int(np.argmin(delta_pct))

    return ResultadoDistributivo(
        nombre_escenario=escenario.nombre,
        quintiles=quintiles,
        delta_gini=round(delta_gini, 4),
        gini_escenario=round(gini_escenario, 4),
        es_progresivo=delta_gini < 0,
        quintil_mas_beneficiado=idx_max + 1,
        quintil_mas_perjudicado=idx_min + 1,
    )
