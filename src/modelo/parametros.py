"""Parámetros base 2026 del modelo macro-fiscal.

Fuente primaria: DIPRES, Informe de Finanzas Públicas 4T 2025 (febrero 2026)
y Ley 21.796. Cada constante incluye su fuente bibliográfica.
"""

# ---------------------------------------------------------------------------
# PIB y crecimiento tendencial
# ---------------------------------------------------------------------------

# PIB nominal 2026 estimado, en billones CLP
# Fuente: IFP 4T25, DIPRES
PIB_NOMINAL_2026: float = 353.3

# Crecimiento tendencial del PIB no minero 2026 (fracción decimal, no %)
# Fuente: Comité Consultivo del PIB No Minero Tendencial 2025, DIPRES
CREC_TENDENCIAL_NO_MINERO_2026: float = 0.026

# Crecimiento tendencial del PIB total 2026–2030 promedio
# Fuente: Comité Consultivo + Banco Central
CREC_TENDENCIAL_TOTAL: float = 0.022

# Crecimiento PTF tendencial anual
# Fuente: Comité Consultivo 2025
CREC_PTF_TENDENCIAL: float = 0.0035

# Participación del trabajo en el PIB (parámetro Cobb-Douglas, alpha)
# Fuente: Banco Central de Chile, Recuadro V.1 IPoM Diciembre 2021
ALPHA_TRABAJO: float = 0.5

# ---------------------------------------------------------------------------
# Variables fiscales base 2026
# ---------------------------------------------------------------------------

# Gasto público total 2026 en billones CLP
# Fuente: IFP 4T25, DIPRES
GASTO_TOTAL_2026: float = 85.8

# Gasto total como porcentaje del PIB
# Fuente: IFP 4T25, DIPRES
GASTO_PIB_2026: float = 0.238

# Ingresos efectivos 2026 en billones CLP
# Fuente: IFP 4T25, DIPRES
INGRESOS_EFECTIVOS_2026: float = 79.2

# Ingresos efectivos como porcentaje del PIB
# Fuente: IFP 4T25, DIPRES
INGRESOS_PIB_2026: float = 0.220

# Ingresos estructurales 2026 en billones CLP
# Fuente: IFP 4T25, DIPRES
INGRESOS_ESTRUCTURALES_2026: float = 76.2

# Ingresos estructurales como porcentaje del PIB
# Fuente: IFP 4T25, DIPRES
INGRESOS_ESTRUCTURALES_PIB_2026: float = 0.212

# Déficit efectivo 2026 proyectado (% PIB, positivo = déficit)
# Fuente: IFP 4T25, DIPRES
DEFICIT_EFECTIVO_2026: float = 0.018

# Déficit cíclicamente ajustado 2026 (% PIB)
# Fuente: IFP 4T25, DIPRES
DEFICIT_ESTRUCTURAL_2026: float = 0.027

# Deuda bruta gobierno central 2026 (% PIB)
# Fuente: IFP 4T25, DIPRES
DEUDA_PIB_2026: float = 0.432

# Deuda bruta gobierno central 2026 en billones CLP
# Fuente: IFP 4T25, DIPRES
DEUDA_NOMINAL_2026: float = 152.6

# Meta de deuda prudente (% PIB)
# Fuente: Decreto 542/2025 Hacienda
META_DEUDA_PRUDENTE: float = 0.45

# ---------------------------------------------------------------------------
# Tasas impositivas base
# ---------------------------------------------------------------------------

# Tasa IVA vigente (fracción decimal)
# Fuente: DL 825
TASA_IVA: float = 0.19

# Tasa IDPC régimen general (fracción decimal)
# Fuente: Ley sobre Impuesto a la Renta
TASA_IDPC: float = 0.27

# Tasa IDPC Pyme 14D transitoria 2025 (fracción decimal)
# Fuente: SII
TASA_IDPC_PYME: float = 0.125

# Participación recaudación IVA en recaudación tributaria (aprox.)
# Fuente: DIPRES
PART_IVA_EN_RECAUDACION: float = 0.50

# Participación recaudación renta en recaudación tributaria (aprox.)
# Fuente: DIPRES
PART_RENTA_EN_RECAUDACION: float = 0.40

# Recaudación corporativa IDPC como % del PIB
# Fuente: Hacienda 2026
RECAUDACION_IDPC_PIB: float = 0.045

# Recaudación IVA base 2026 en billones CLP (aprox. 50% de ingresos efectivos)
# Derivado de: IFP 4T25 + participación IVA
RECAUDACION_IVA_2026: float = 79.2 * 0.50  # ≈ 39.6 bn

# ---------------------------------------------------------------------------
# Política monetaria
# ---------------------------------------------------------------------------

# Tasa de Política Monetaria (TPM) diciembre 2025
# Fuente: Banco Central de Chile, dic 2025
TPM_2026: float = 0.045

# TPM neutral (punto medio del rango estimado)
# Fuente: IPoM Diciembre 2025
TPM_NEUTRAL: float = 0.0425

# Tipo de cambio supuesto presupuesto (CLP/USD)
# Fuente: IFP 4T25
TIPO_DE_CAMBIO_2026: float = 941.0

# Precio referencia cobre (USc/lb)
# Fuente: Comité Cobre, julio 2025
PRECIO_COBRE_REFERENCIA: float = 438.0

# ---------------------------------------------------------------------------
# Multiplicadores fiscales (Fornero, Guerra-Salas y Pérez, 2019, BCCh)
# ---------------------------------------------------------------------------

# Multiplicador del gasto total agregado
# Fuente: Fornero et al. (2019), Multiplicadores Fiscales en Chile, BCCh
MULT_GASTO_TOTAL: float = 1.0

# Multiplicador del consumo de gobierno (pico)
# Fuente: Fornero et al. (2019)
MULT_CONSUMO_GOB: float = 2.0

# Multiplicador de la inversión pública (pico)
# Fuente: Fornero et al. (2019)
MULT_INVERSION_PUB: float = 2.0

# Multiplicador de transferencias
# Fuente: Fornero et al. (2019)
MULT_TRANSFERENCIAS: float = 0.7

# Años en que el efecto multiplicador decae a cero (gasto)
# Fuente: Fornero et al. (2019), especificación técnica sec. 3.2
DECAY_MULT_ANIOS: int = 3

# ---------------------------------------------------------------------------
# Elasticidades tributarias (recaudación–PIB)
# ---------------------------------------------------------------------------

# Elasticidad impuestos directos (Renta) — estimación oficial DIPRES
# Fuente: Rodríguez, Escobar y Jorratt (2009), DIPRES
ELAS_RENTA_PIB_DIPRES: float = 1.63

# Elasticidad impuestos indirectos (IVA) — estimación oficial DIPRES
# Fuente: Rodríguez, Escobar y Jorratt (2009), DIPRES
ELAS_IVA_PIB_DIPRES: float = 1.04

# Elasticidad impuestos directos (Renta) — estimación alternativa
# Fuente: Cerda, Mies y Salas (2019), CLAPES UC (punto medio del rango 1.83–1.90)
ELAS_RENTA_PIB_CLAPES: float = 1.865

# Elasticidad impuestos indirectos (IVA) — estimación alternativa
# Fuente: Cerda, Mies y Salas (2019), CLAPES UC (punto medio del rango 1.24–1.40)
ELAS_IVA_PIB_CLAPES: float = 1.32

# ---------------------------------------------------------------------------
# Cambio de tasa impositiva — efectos directos
# ---------------------------------------------------------------------------

# Recaudación adicional por cada +1pp de IVA (billones CLP)
# Fuente: Especificación técnica sec. 3.3 (sobre base ~$30 bn IVA neto)
DELTA_T_IVA_POR_PP: float = 1.6

# Cambio de recaudación por cada 1pp de IDPC (% PIB, misma dirección que tasa)
# Fuente: Hacienda 2026 — "cada −1pp IDPC ≈ −0,13% PIB recaudación"
DELTA_T_IDPC_POR_PP: float = 0.0013  # 0,13% PIB por pp (en la dirección del cambio)

# ---------------------------------------------------------------------------
# Inversión privada — sensibilidad al IDPC
# ---------------------------------------------------------------------------

# Elasticidad FBKF privada respecto al IDPC (negativa: sube tasa → cae inversión)
# Fuente: SOFOFA, basada en Comisión Marfán 2023
ELAS_INV_IDPC: float = -0.5

# Efecto en PIB de largo plazo por cada −1pp de IDPC (% PIB nivel, a 10 años)
# Fuente: Comisión Marfán (2023)
DELTA_PIB_LARGO_POR_PP_IDPC: float = 0.0065  # +0,65% PIB en nivel por pp

# ---------------------------------------------------------------------------
# Brecha de cumplimiento tributario (Jorratt, 2024, SII)
# ---------------------------------------------------------------------------

# Brecha IVA (% PIB)
# Fuente: Jorratt (2024), Estimación de la evasión tributaria en Chile
BRECHA_IVA_PIB: float = 0.018

# Tasa de incumplimiento IVA (fracción decimal)
# Fuente: Jorratt (2024)
TASA_INCUMPLIMIENTO_IVA: float = 0.184

# Brecha Primera Categoría (IDPC) (% PIB)
# Fuente: Jorratt (2024)
BRECHA_IDPC_PIB: float = 0.047

# Tasa de incumplimiento IDPC (fracción decimal)
# Fuente: Jorratt (2024)
TASA_INCUMPLIMIENTO_IDPC: float = 0.514

# Brecha total (IVA + Primera Categoría) (% PIB)
# Fuente: Jorratt (2024)
BRECHA_TOTAL_PIB: float = 0.065

# ---------------------------------------------------------------------------
# Curva de Phillips (inflación)
# ---------------------------------------------------------------------------

# Sensibilidad de la inflación a la brecha del producto (coeficiente phi)
# Fuente: especificación técnica sec. 3.7 (estimaciones post-2010 Chile)
PHI_PHILLIPS: float = 0.15

# ---------------------------------------------------------------------------
# Deuda y servicio
# ---------------------------------------------------------------------------

# Fracción de la deuda en moneda extranjera
# Fuente: especificación técnica sec. 3.5
FRAC_DEUDA_EXTERNA: float = 0.40

# Costo adicional en intereses por +100pb de TPM (% PIB acumulado a 5 años)
# Fuente: especificación técnica sec. 3.5
DELTA_INT_POR_100PB: float = 0.004

# Tasa de interés implícita promedio de la deuda (supuesto base)
# Derivado de: TPM vigente + spread soberano típico
# TODO: calibrar con dato oficial de Hacienda sobre tasa promedio de cupones
R_DEUDA_BASE: float = 0.055

# Pass-through de TPM a tasas de mercado a 1 año
# Fuente: especificación técnica sec. 4.3
PASS_THROUGH_TPM_1A: float = 0.7

# Pass-through de TPM a tasas de mercado a 2 años (completo)
# Fuente: especificación técnica sec. 4.3
PASS_THROUGH_TPM_2A: float = 1.0

# Elasticidad del consumo a la tasa de interés (negativa)
# Fuente: especificación técnica sec. 4.3
ELAS_CONSUMO_TASA: float = -0.3

# Elasticidad de la inversión privada a la tasa de interés (negativa)
# Fuente: especificación técnica sec. 4.3
ELAS_INV_TASA: float = -0.5

# ---------------------------------------------------------------------------
# Multiplicadores ministeriales (ponderados por tipo de gasto)
# ---------------------------------------------------------------------------

# Ministerio de Obras Públicas: 80% inversión / 20% consumo
# Derivado de: Fornero et al. (2019) y supuesto de composición de gasto MOP
MULT_MOP: float = 0.80 * MULT_INVERSION_PUB + 0.20 * MULT_CONSUMO_GOB

# Salud: 30% inversión / 70% consumo
# Derivado de: Fornero et al. (2019) y supuesto de composición de gasto Minsal
MULT_SALUD: float = 0.30 * MULT_INVERSION_PUB + 0.70 * MULT_CONSUMO_GOB

# Trabajo y Previsión: 90% transferencias / 10% consumo
# Derivado de: Fornero et al. (2019) y supuesto de composición de gasto Mintrab
MULT_TRABAJO: float = 0.90 * MULT_TRANSFERENCIAS + 0.10 * MULT_CONSUMO_GOB
