"""Dataclasses para resultados del módulo distributivo."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ImpactoQuintil:
    """Impacto distributivo en un quintil de ingreso."""

    quintil: int                        # 1–5
    delta_ingreso_disponible_pct: float  # % cambio en ingreso disponible
    delta_ingreso_disponible_abs: float  # Miles CLP/mes per cápita
    contribucion_iva: float              # Efecto IVA (negativo = más carga)
    contribucion_idpc: float             # Efecto IDPC (negativo = más carga)
    contribucion_transferencias: float   # Efecto transferencias (positivo = más ingreso)
    contribucion_consumo_gob: float      # Efecto consumo gobierno
    contribucion_inversion: float        # Efecto inversión pública


@dataclass
class ResultadoDistributivo:
    """Resultado completo del módulo distributivo para un escenario."""

    nombre_escenario: str
    quintiles: list[ImpactoQuintil] = field(default_factory=list)
    delta_gini: float = 0.0              # Cambio en Gini (negativo = más igualitario)
    gini_escenario: float = 0.0          # Gini resultante
    es_progresivo: bool = False          # True si reduce desigualdad
    quintil_mas_beneficiado: int = 0     # 1–5
    quintil_mas_perjudicado: int = 0     # 1–5
