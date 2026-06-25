"""Dataclasses de output del modelo macro-fiscal."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ProyeccionAnual:
    """Resultado proyectado para un año calendario."""

    anio: int
    pib_real_var: float  # Variación % del PIB real respecto al año anterior
    pib_nominal: float  # PIB nominal en billones CLP
    recaudacion: float  # Recaudación tributaria total en billones CLP
    gasto: float  # Gasto público total en billones CLP
    balance_efectivo_pib: float  # Balance fiscal efectivo (% PIB), negativo = déficit
    balance_estructural_pib: float  # Balance cíclicamente ajustado (% PIB)
    deuda_pib: float  # Deuda bruta gobierno central (% PIB)
    inversion_privada_var: float  # Variación % FBKF privada
    inflacion: float  # Inflación anual (%)
    brecha_producto: float  # Brecha del producto (% del PIB tendencial)


@dataclass(frozen=True)
class ProyeccionMultianual:
    """Serie de proyecciones anuales para un escenario dado."""

    nombre_escenario: str
    anios: list[ProyeccionAnual] = field(default_factory=list)

    def get_anio(self, anio: int) -> ProyeccionAnual:
        for p in self.anios:
            if p.anio == anio:
                return p
        raise KeyError(f"Año {anio} no encontrado en la proyección")


@dataclass(frozen=True)
class ResumenEscenario:
    """KPIs agregados de un escenario respecto a la línea base."""

    nombre_escenario: str
    # PIB acumulado adicional vs línea base, en pp de PIB (suma de diferencias anuales)
    delta_pib_acumulado_pp: float
    # Deuda/PIB al final del horizonte de simulación (%)
    deuda_terminal_pib: float
    # Recaudación acumulada adicional vs línea base en billones CLP
    delta_recaudacion_acumulada: float
    # Balance fiscal promedio del período (% PIB)
    balance_promedio_pib: float
    # Año en que la deuda supera la meta prudente (None si no sucede)
    anio_supera_meta_deuda: int | None
