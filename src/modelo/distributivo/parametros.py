"""Parámetros distributivos por quintil de ingreso — Chile.

Fuentes:
  - Participación ingreso autónomo: CASEN 2022, MDS (tabla de distribución).
  - Participación consumo:          CASEN 2022, ENE-Gasto (estimado por Engel curves).
  - Incidencia IVA:                 Jorratt (2010) SII; actualizado con SII (2024).
  - Incidencia IDPC:                Comisión Marfán (2023) — concentrado en Q5.
  - Incidencia transferencias:      DIPRES (2023) Informe de Finanzas Públicas.
  - Coeficiente Gini base:          CASEN 2022 (ingreso per cápita).

Todos los vectores tienen longitud 5: [Q1, Q2, Q3, Q4, Q5].
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# Participación en ingreso autónomo (% del total)  — CASEN 2022
# ---------------------------------------------------------------------------
# Q1=4.5%, Q2=8.9%, Q3=13.7%, Q4=21.5%, Q5=51.4%
PARTICIPACION_INGRESO = np.array([0.045, 0.089, 0.137, 0.215, 0.514])

# ---------------------------------------------------------------------------
# Participación en consumo final de hogares (% del total)
# Estimado a partir de curvas de Engel sobre CASEN 2022 + IPC desagregado.
# Consumo más igualitario que ingreso (Q1 consume proporcionalmente más).
# ---------------------------------------------------------------------------
PARTICIPACION_CONSUMO = np.array([0.082, 0.126, 0.170, 0.222, 0.400])

# ---------------------------------------------------------------------------
# Incidencia del IVA por quintil (fracción de la recaudación IVA soportada)
# Fuente: Jorratt (2010) Table 3; ajustado con variación de consumo CASEN 2022.
# El IVA es regresivo: Q1 soporta 9.8% de la recaudación pero tiene 4.5% del ingreso.
# ---------------------------------------------------------------------------
INCIDENCIA_IVA = np.array([0.098, 0.138, 0.178, 0.223, 0.363])

# ---------------------------------------------------------------------------
# Incidencia del IDPC (Impuesto de Primera Categoría) por quintil
# Fuente: Comisión Marfán (2023) — concentrado en quintil 5 (accionistas).
# Q5 absorbe ~87% por estructura de propiedad empresarial.
# ---------------------------------------------------------------------------
INCIDENCIA_IDPC = np.array([0.005, 0.010, 0.020, 0.095, 0.870])

# ---------------------------------------------------------------------------
# Incidencia de transferencias monetarias por quintil (fracción del gasto)
# Fuente: DIPRES (2023) IFP Anexo distributivo.
# Progresivas: Q1 y Q2 reciben la mayor parte (pensión solidaria, SUF, AUF, etc.)
# ---------------------------------------------------------------------------
INCIDENCIA_TRANSFERENCIAS = np.array([0.310, 0.270, 0.195, 0.140, 0.085])

# ---------------------------------------------------------------------------
# Incidencia del consumo de gobierno por quintil
# Servicios públicos (salud, educación, seguridad) — relativamente igualitario
# con leve progresividad hacia Q1-Q3. Fuente: DIPRES (2023).
# ---------------------------------------------------------------------------
INCIDENCIA_CONSUMO_GOB = np.array([0.240, 0.220, 0.200, 0.185, 0.155])

# ---------------------------------------------------------------------------
# Incidencia de inversión pública por quintil
# Infraestructura: beneficia proporcionalmente más a quintiles bajos
# (acceso a conectividad, agua potable rural). Fuente: MOP estimación propia.
# ---------------------------------------------------------------------------
INCIDENCIA_INVERSION_PUB = np.array([0.220, 0.210, 0.200, 0.195, 0.175])

# ---------------------------------------------------------------------------
# Gini base (ingreso per cápita autónomo) — CASEN 2022
# ---------------------------------------------------------------------------
GINI_BASE = 0.516

# ---------------------------------------------------------------------------
# Ingreso autónomo promedio por quintil (miles CLP/mes, 2022 → deflactado a 2026)
# CASEN 2022 ingreso per cápita × factor inflación acumulada 2022-2026 (~1.24)
# ---------------------------------------------------------------------------
_INGRESO_CASEN_2022 = np.array([93.4, 264.8, 458.2, 754.6, 2_104.3])  # miles CLP/mes
FACTOR_DEFLACTOR = 1.24  # inflación acumulada 2022-2026 estimada
INGRESO_BASE_Q = _INGRESO_CASEN_2022 * FACTOR_DEFLACTOR  # miles CLP/mes per cápita 2026

# ---------------------------------------------------------------------------
# Tamaño de hogares promedio por quintil (personas/hogar) — CASEN 2022
# ---------------------------------------------------------------------------
PERSONAS_HOGAR_Q = np.array([3.8, 3.5, 3.2, 2.9, 2.5])

# Número de hogares por quintil (millones) — 20% del total ~7.1M hogares
N_HOGARES_Q = np.full(5, 7_100_000 * 0.20)  # ~1.42M hogares por quintil
