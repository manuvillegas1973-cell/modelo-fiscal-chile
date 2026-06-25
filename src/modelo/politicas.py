"""Modelos pydantic de input para políticas públicas."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Política tributaria
# ---------------------------------------------------------------------------


class PoliticaTributaria(BaseModel):
    """Cambios en las tasas y bases tributarias respecto a la línea base 2026."""

    tasa_iva: Annotated[float, Field(ge=0.15, le=0.25, description="Tasa IVA [0.15–0.25]")] = 0.19
    tasa_idpc: Annotated[
        float, Field(ge=0.18, le=0.35, description="Tasa IDPC régimen general [0.18–0.35]")
    ] = 0.27
    tasa_igc_max: Annotated[
        float, Field(ge=0.30, le=0.50, description="Tramo máx. IGC [0.30–0.50]")
    ] = 0.40
    royalty_minero: Annotated[
        float, Field(ge=0.0, le=0.15, description="Royalty/imp. específico minería [0–0.15]")
    ] = 0.0
    # Cierre de brecha: 0 = sin acción, 1 = cierre total teórico
    cierre_brecha_iva: Annotated[
        float, Field(ge=0.0, le=1.0, description="Fracción de brecha IVA cerrada [0–1]")
    ] = 0.0
    cierre_brecha_idpc: Annotated[
        float, Field(ge=0.0, le=1.0, description="Fracción de brecha IDPC cerrada [0–1]")
    ] = 0.0


# ---------------------------------------------------------------------------
# Política de gasto
# ---------------------------------------------------------------------------


class PoliticaGasto(BaseModel):
    """Cambios en el gasto público como delta sobre el PIB base."""

    delta_consumo_gob_pib: Annotated[
        float, Field(ge=-0.05, le=0.05, description="Δ consumo de gobierno / PIB")
    ] = 0.0
    delta_inversion_publica_pib: Annotated[
        float, Field(ge=-0.05, le=0.05, description="Δ inversión pública / PIB")
    ] = 0.0
    delta_transferencias_pib: Annotated[
        float, Field(ge=-0.05, le=0.05, description="Δ transferencias / PIB")
    ] = 0.0
    # Reasignación por ministerio: dict {nombre_min: Δ billones CLP}, suma cero si pura reasignación
    reasignacion_por_ministerio: dict[str, float] = Field(
        default_factory=dict,
        description="Reasignación entre ministerios en billones CLP (suma cero = neutral)",
    )


# ---------------------------------------------------------------------------
# Política monetaria
# ---------------------------------------------------------------------------


class PoliticaMonetaria(BaseModel):
    """Supuesto contrafactual de TPM (Banco Central autónomo — solo simulación)."""

    tpm: Annotated[
        float, Field(ge=0.005, le=0.12, description="Tasa de Política Monetaria [0.5%–12%]")
    ] = 0.045


# ---------------------------------------------------------------------------
# Reforma estructural
# ---------------------------------------------------------------------------


class ReformaEstructural(BaseModel):
    """Shocks permanentes al PIB tendencial vía PTF o participación laboral."""

    # Adición anual al crecimiento de PTF (pp por año)
    delta_ptf: Annotated[
        float, Field(ge=-0.02, le=0.02, description="Δ crecimiento PTF anual (pp)")
    ] = 0.0
    # Adición a la tasa de variación de la participación laboral (pp por año)
    delta_participacion_laboral: Annotated[
        float, Field(ge=-0.02, le=0.02, description="Δ crecimiento participación laboral (pp)")
    ] = 0.0


# ---------------------------------------------------------------------------
# Escenario de política (agregador)
# ---------------------------------------------------------------------------


class EscenarioPolitica(BaseModel):
    """Combinación completa de políticas para una simulación."""

    nombre: str = "Escenario sin nombre"
    descripcion: str = ""
    tributaria: PoliticaTributaria = Field(default_factory=PoliticaTributaria)
    gasto: PoliticaGasto = Field(default_factory=PoliticaGasto)
    monetaria: PoliticaMonetaria = Field(default_factory=PoliticaMonetaria)
    estructural: ReformaEstructural = Field(default_factory=ReformaEstructural)
