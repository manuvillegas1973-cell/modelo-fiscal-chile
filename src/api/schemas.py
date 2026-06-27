"""Esquemas Pydantic de request/response para la API REST.

Separa las representaciones de la API de los dataclasses internos del modelo
para poder versionar ambos de forma independiente.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from modelo.politicas import (
    EscenarioPolitica,
)

# ---------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------


class SimularRequest(BaseModel):
    """Body del POST /simular.

    Todos los campos son opcionales; omitir equivale a línea base.
    """

    escenario: EscenarioPolitica = Field(
        default_factory=EscenarioPolitica,
        description="Vector de políticas a simular",
    )
    horizonte: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Años de proyección (1–20)",
    )
    incluir_linea_base: bool = Field(
        default=True,
        description="Si True, incluye la proyección de línea base en la respuesta",
    )


# ---------------------------------------------------------------------------
# Response — proyección anual
# ---------------------------------------------------------------------------


class ProyeccionAnualOut(BaseModel):
    anio: int
    pib_real_var: float = Field(description="Var. % PIB real vs año anterior")
    pib_nominal: float = Field(description="PIB nominal (billones CLP)")
    recaudacion: float = Field(description="Recaudación tributaria (billones CLP)")
    gasto: float = Field(description="Gasto público (billones CLP)")
    balance_efectivo_pib: float = Field(description="Balance fiscal efectivo (% PIB)")
    balance_estructural_pib: float = Field(description="Balance estructural (% PIB)")
    deuda_pib: float = Field(description="Deuda/PIB (%)")
    inversion_privada_var: float = Field(description="Var. % FBKF privada")
    inflacion: float = Field(description="Inflación anual (%)")
    brecha_producto: float = Field(description="Brecha del producto (% PIB tendencial)")


class ProyeccionMultianualOut(BaseModel):
    nombre_escenario: str
    anios: list[ProyeccionAnualOut]


class ResumenEscenarioOut(BaseModel):
    nombre_escenario: str
    delta_pib_acumulado_pp: float = Field(
        description="PIB adicional acumulado vs línea base (pp)"
    )
    deuda_terminal_pib: float = Field(description="Deuda/PIB al final del horizonte (%)")
    delta_recaudacion_acumulada: float = Field(
        description="Recaudación adicional acumulada vs línea base (billones CLP)"
    )
    balance_promedio_pib: float = Field(description="Balance fiscal promedio del período (% PIB)")
    anio_supera_meta_deuda: int | None = Field(
        description="Año en que deuda supera meta prudente (null si no ocurre)"
    )


# ---------------------------------------------------------------------------
# Response — completo
# ---------------------------------------------------------------------------


class SimularResponse(BaseModel):
    escenario: ProyeccionMultianualOut
    resumen: ResumenEscenarioOut
    linea_base: ProyeccionMultianualOut | None = None
