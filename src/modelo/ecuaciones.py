"""Funciones puras que implementan el sistema de ecuaciones 3.1–3.8.

Cada función es independiente, sin side effects, y referencia la fuente
bibliográfica de sus coeficientes en el docstring.
"""

from __future__ import annotations

from modelo import parametros as P

# ---------------------------------------------------------------------------
# 3.1 PIB tendencial (Cobb-Douglas)
# ---------------------------------------------------------------------------


def crec_pib_tendencial(
    delta_ptf: float,
    delta_participacion_laboral: float,
    delta_capital: float = 0.0,
) -> float:
    """Ecuación 3.1 — variación anual del PIB tendencial.

    ΔY_tend = ΔPTF + α·ΔL + (1−α)·ΔK

    Coeficiente α = 0,5. Fuente: Banco Central de Chile, Recuadro V.1 IPoM Diciembre 2021.

    Args:
        delta_ptf: Variación PTF (pp anual, ej. 0.0035 para el 0,35% tendencial).
        delta_participacion_laboral: Variación participación laboral (pp anual).
        delta_capital: Variación stock de capital (pp anual). Default 0 (tendencial constante).

    Returns:
        Variación porcentual del PIB tendencial (fracción decimal).
    """
    alpha = P.ALPHA_TRABAJO
    return delta_ptf + alpha * delta_participacion_laboral + (1.0 - alpha) * delta_capital


# ---------------------------------------------------------------------------
# 3.2 PIB efectivo con multiplicadores fiscales
# ---------------------------------------------------------------------------


def shock_multiplicador_fiscal(
    delta_consumo_gob_pib: float,
    delta_inversion_publica_pib: float,
    delta_transferencias_pib: float,
    anio_del_shock: int,
    anio_actual: int,
) -> float:
    """Ecuación 3.2 — aporte de los shocks fiscales al crecimiento del PIB real en un año.

    El multiplicador es pico en t=0 y decae linealmente a 0 en ~3 años.
    Fuente multiplicadores: Fornero, Guerra-Salas y Pérez (2019), BCCh.

    Args:
        delta_consumo_gob_pib: Δ consumo de gobierno / PIB (permanente desde t=0).
        delta_inversion_publica_pib: Δ inversión pública / PIB (permanente desde t=0).
        delta_transferencias_pib: Δ transferencias / PIB (permanente desde t=0).
        anio_del_shock: Año en que se aplica la política (año 0).
        anio_actual: Año para el que se calcula el efecto.

    Returns:
        Aporte al crecimiento del PIB real (pp, fracción decimal).
    """
    lag = anio_actual - anio_del_shock
    if lag < 0 or lag >= P.DECAY_MULT_ANIOS:
        return 0.0
    # Decaimiento lineal: peso = 1 en lag=0, → 0 en lag=DECAY_MULT_ANIOS
    peso = 1.0 - lag / P.DECAY_MULT_ANIOS
    efecto = (
        P.MULT_CONSUMO_GOB * delta_consumo_gob_pib
        + P.MULT_INVERSION_PUB * delta_inversion_publica_pib
        + P.MULT_TRANSFERENCIAS * delta_transferencias_pib
    ) * peso
    return efecto


def crec_pib_efectivo(
    crec_tendencial: float,
    shock_fiscal_pp: float,
    shock_monetario_pp: float = 0.0,
    shock_externo_pp: float = 0.0,
) -> float:
    """Ecuación 3.2 — variación del PIB efectivo.

    ΔY_t = ΔY_tend + Σ multiplicadores·shocks + ε

    Args:
        crec_tendencial: Crecimiento tendencial del período (fracción decimal).
        shock_fiscal_pp: Aporte neto de los shocks fiscales (fracción decimal).
        shock_monetario_pp: Aporte de la política monetaria (fracción decimal). Default 0.
        shock_externo_pp: Aporte de shocks externos (fracción decimal). Default 0.

    Returns:
        Variación del PIB efectivo (fracción decimal).
    """
    return crec_tendencial + shock_fiscal_pp + shock_monetario_pp + shock_externo_pp


# ---------------------------------------------------------------------------
# 3.3 Recaudación tributaria
# ---------------------------------------------------------------------------


def delta_recaudacion_ciclo(
    recaudacion_base: float,
    crec_pib: float,
    elasticidad_iva: float = P.ELAS_IVA_PIB_DIPRES,
    elasticidad_renta: float = P.ELAS_RENTA_PIB_DIPRES,
) -> float:
    """Ecuación 3.3a — cambio de recaudación por ciclo económico (elasticidad PIB).

    Fuente elasticidades default: Rodríguez, Escobar y Jorratt (2009), DIPRES.
    Alternativa Cerda et al. (2019), CLAPES UC, pasada como parámetro.

    Args:
        recaudacion_base: Recaudación total del año anterior (billones CLP).
        crec_pib: Crecimiento del PIB nominal (fracción decimal).
        elasticidad_iva: Elasticidad recaudación IVA–PIB.
        elasticidad_renta: Elasticidad recaudación renta–PIB.

    Returns:
        Cambio en recaudación total (billones CLP) debido al ciclo.
    """
    parte_iva = recaudacion_base * P.PART_IVA_EN_RECAUDACION
    parte_renta = recaudacion_base * P.PART_RENTA_EN_RECAUDACION
    resto = recaudacion_base * (1.0 - P.PART_IVA_EN_RECAUDACION - P.PART_RENTA_EN_RECAUDACION)
    delta_iva = parte_iva * elasticidad_iva * crec_pib
    delta_renta = parte_renta * elasticidad_renta * crec_pib
    delta_resto = resto * 1.0 * crec_pib  # elasticidad unitaria para el resto
    return delta_iva + delta_renta + delta_resto


def delta_recaudacion_tasa_iva(delta_tasa_iva_pp: float) -> float:
    """Ecuación 3.3b — cambio en recaudación por modificación de tasa IVA.

    Cada +1pp de IVA ≈ +$1,6 billones sobre base ~$30 bn IVA neto.
    Fuente: especificación técnica sec. 3.3; Hacienda 2026.

    Args:
        delta_tasa_iva_pp: Cambio en tasa IVA en puntos porcentuales
                           (ej. 1.0 para subir de 19% a 20%).

    Returns:
        Cambio en recaudación IVA (billones CLP).
    """
    return delta_tasa_iva_pp * P.DELTA_T_IVA_POR_PP


def delta_recaudacion_tasa_idpc(
    delta_tasa_idpc_pp: float,
    pib_nominal: float,
) -> float:
    """Ecuación 3.3c — cambio en recaudación por modificación de tasa IDPC.

    Cada −1pp IDPC ≈ −0,13% PIB en recaudación (estática).
    Fuente: Hacienda 2026.

    Args:
        delta_tasa_idpc_pp: Cambio en tasa IDPC en puntos porcentuales
                            (negativo si baja, ej. −4).
        pib_nominal: PIB nominal del año (billones CLP).

    Returns:
        Cambio en recaudación IDPC (billones CLP).
    """
    return delta_tasa_idpc_pp * abs(P.DELTA_T_IDPC_POR_PP) * pib_nominal / abs(P.DELTA_T_IDPC_POR_PP)
    # Simplificado: delta_tasa_idpc_pp * DELTA_T_IDPC_POR_PP * pib_nominal
    # DELTA_T_IDPC_POR_PP ya es -0.0013 por pp, por lo que:
    # Δrecaudación = delta_pp × (-0,0013 billones/pp por unidad de PIB) × PIB


def delta_recaudacion_tasa_idpc_v2(
    delta_tasa_idpc_pp: float,
    pib_nominal: float,
) -> float:
    """Versión simplificada corregida de ecuación 3.3c.

    Fuente: Hacienda 2026 — cada −1pp IDPC ≈ −0,13% PIB.
    """
    # Si delta es −4pp, efecto = −4 × (−0,0013) × PIB = +0,0052 × PIB (pierde recaudación)
    # Convención: DELTA_T_IDPC_POR_PP = −0.0013, un pp de baja → −0.0013 × PIB de pérdida
    return delta_tasa_idpc_pp * P.DELTA_T_IDPC_POR_PP * pib_nominal


def delta_recaudacion_cierre_brecha(
    cierre_iva: float,
    cierre_idpc: float,
    pib_nominal: float,
) -> float:
    """Cambio en recaudación por cierre de brechas de cumplimiento tributario.

    Brecha total IVA + IDPC = 6,5% del PIB según Jorratt (2024), SII.

    Args:
        cierre_iva: Fracción de la brecha IVA cerrada [0–1].
        cierre_idpc: Fracción de la brecha IDPC cerrada [0–1].
        pib_nominal: PIB nominal del año (billones CLP).

    Returns:
        Recaudación adicional (billones CLP).
    """
    delta_iva = cierre_iva * P.BRECHA_IVA_PIB * pib_nominal
    delta_idpc = cierre_idpc * P.BRECHA_IDPC_PIB * pib_nominal
    return delta_iva + delta_idpc


# ---------------------------------------------------------------------------
# 3.4 Inversión privada (sensibilidad al IDPC)
# ---------------------------------------------------------------------------


def delta_inversion_privada(
    tasa_idpc_actual: float,
    tasa_idpc_base: float = P.TASA_IDPC,
    tasa_interes_delta: float = 0.0,
) -> float:
    """Ecuación 3.4 — variación porcentual de la FBKF privada.

    Δ%I_p = ε_I · Δτ_IDPC + ε_inv_tasa · Δtasa_interes

    Elasticidad IDPC: ε_I = −0,5 (SOFOFA / Comisión Marfán 2023).
    Elasticidad tasa: ε_inv = −0,5 (especificación técnica sec. 4.3).

    Args:
        tasa_idpc_actual: Tasa IDPC nueva (fracción decimal).
        tasa_idpc_base: Tasa IDPC de referencia (fracción decimal), default 27%.
        tasa_interes_delta: Cambio en tasa de mercado relevante (pp, fracción decimal).

    Returns:
        Variación porcentual de la inversión privada (fracción decimal).
    """
    delta_idpc = tasa_idpc_actual - tasa_idpc_base
    efecto_idpc = P.ELAS_INV_IDPC * delta_idpc
    efecto_tasa = P.ELAS_INV_TASA * tasa_interes_delta
    return efecto_idpc + efecto_tasa


def delta_pib_largo_plazo_idpc(
    tasa_idpc_actual: float,
    tasa_idpc_base: float = P.TASA_IDPC,
    anios_transcurridos: int = 0,
    horizonte_total: int = 10,
) -> float:
    """Efecto de largo plazo del IDPC sobre el nivel del PIB (distribuido linealmente).

    Cada −1pp IDPC → +0,65% PIB en nivel, distribuido a 10 años.
    Fuente: Comisión Marfán (2023).

    Args:
        tasa_idpc_actual: Tasa IDPC nueva (fracción decimal).
        tasa_idpc_base: Tasa IDPC base (fracción decimal).
        anios_transcurridos: Número de años desde que se aplicó el cambio.
        horizonte_total: Años totales para distribución del efecto (default 10).

    Returns:
        Adición al crecimiento anual del PIB (fracción decimal) en ese año.
    """
    if anios_transcurridos >= horizonte_total:
        return 0.0
    delta_pp = (tasa_idpc_actual - tasa_idpc_base) * 100  # en pp
    efecto_nivel_total = -delta_pp * P.DELTA_PIB_LARGO_POR_PP_IDPC  # positivo si baja tasa
    return efecto_nivel_total / horizonte_total


# ---------------------------------------------------------------------------
# 3.5 Servicio de la deuda
# ---------------------------------------------------------------------------


def costo_intereses(
    deuda_anterior: float,
    pib_anterior: float,
    tpm: float,
    r_base: float = P.R_DEUDA_BASE,
    frac_externa: float = P.FRAC_DEUDA_EXTERNA,
) -> float:
    """Ecuación 3.5 — costo de intereses de la deuda pública (billones CLP).

    Costo = D_{t-1} × r_promedio_ponderado
    r_prom = (1−f_ext)×r_interna + f_ext×r_externa

    La tasa interna se ancla a TPM; la externa al r_base.
    Fuente: especificación técnica sec. 3.5.

    Args:
        deuda_anterior: Deuda pública al cierre del año anterior (billones CLP).
        pib_anterior: PIB nominal del año anterior (billones CLP).
        tpm: TPM vigente (fracción decimal).
        r_base: Tasa de interés promedio de la deuda (fracción decimal).
        frac_externa: Fracción de la deuda en moneda extranjera.

    Returns:
        Costo de intereses del período (billones CLP).
    """
    r_interna = tpm + 0.005  # spread mínimo sobre TPM
    r_externa = r_base
    r_prom = (1.0 - frac_externa) * r_interna + frac_externa * r_externa
    return deuda_anterior * r_prom


# ---------------------------------------------------------------------------
# 3.6 Acumulación de deuda
# ---------------------------------------------------------------------------


def nueva_deuda(
    deuda_anterior: float,
    gasto: float,
    recaudacion: float,
    intereses: float,
    seignorage: float = 0.0,
) -> float:
    """Ecuación 3.6 — stock de deuda al cierre del período (billones CLP).

    D_t = D_{t-1} + (G_t − T_t) + intereses − seignorage

    Fuente: especificación técnica sec. 3.6 (simplificada, sin ajuste cambiario).

    Args:
        deuda_anterior: Stock de deuda año anterior (billones CLP).
        gasto: Gasto público primario (sin intereses) (billones CLP).
        recaudacion: Recaudación tributaria (billones CLP).
        intereses: Costo de intereses del período (billones CLP).
        seignorage: Señoreaje (fracción del PIB; generalmente 0 en Chile). Default 0.

    Returns:
        Stock de deuda al cierre del año (billones CLP).
    """
    deficit_primario = gasto - recaudacion
    return deuda_anterior + deficit_primario + intereses - seignorage


# ---------------------------------------------------------------------------
# 3.7 Curva de Phillips (inflación)
# ---------------------------------------------------------------------------


def inflacion(
    inflacion_esperada: float,
    brecha_producto: float,
    inflacion_importada: float = 0.0,
    phi: float = P.PHI_PHILLIPS,
) -> float:
    """Ecuación 3.7 — tasa de inflación anual.

    π_t = π^e + φ·y_gap + θ·π_importada

    φ ≈ 0,15 para Chile post-2010.
    Fuente: especificación técnica sec. 3.7.

    Args:
        inflacion_esperada: Expectativa de inflación (fracción decimal).
        brecha_producto: Brecha del producto y_gap (fracción decimal).
        inflacion_importada: Componente importado de la inflación (fracción decimal). Default 0.
        phi: Coeficiente de sensibilidad a la brecha. Default 0,15.

    Returns:
        Tasa de inflación del período (fracción decimal).
    """
    theta = 0.3  # pass-through inflación importada (supuesto)
    return inflacion_esperada + phi * brecha_producto + theta * inflacion_importada


# ---------------------------------------------------------------------------
# 3.8 Brecha del producto
# ---------------------------------------------------------------------------


def brecha_producto(
    pib_efectivo_nivel: float,
    pib_tendencial_nivel: float,
) -> float:
    """Ecuación 3.8 — brecha del producto.

    y_gap = (Y_t − Y_tend_t) / Y_tend_t

    Fuente: especificación técnica sec. 3.8.

    Args:
        pib_efectivo_nivel: PIB real efectivo (índice o nivel real).
        pib_tendencial_nivel: PIB tendencial del mismo período.

    Returns:
        Brecha del producto (fracción decimal; positivo = economía sobre tendencia).
    """
    if pib_tendencial_nivel == 0.0:
        return 0.0
    return (pib_efectivo_nivel - pib_tendencial_nivel) / pib_tendencial_nivel
