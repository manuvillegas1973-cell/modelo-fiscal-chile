# Modelo macro-fiscal del panel de políticas públicas — Chile

**Versión 1.0** · Documento técnico de calibración
*Especifica el sistema de ecuaciones que traduce decisiones de política en efectos macroeconómicos y fiscales medibles, con coeficientes referenciados a la literatura empírica chilena.*

---

## 1. Marco general

El modelo opera en frecuencia anual con horizonte de 5 a 10 años. Se calibra sobre el **año base 2026** y proyecta divergencias respecto a una línea base oficial (DIPRES, Informe de Finanzas Públicas).

Es un modelo **semi-estructural**: no es un DSGE completo, pero usa parámetros derivados de modelos DSGE y SVAR estimados para Chile. La granularidad es suficiente para evaluar el impacto agregado de una decisión y su impacto fiscal, pero no microsimula hogares ni firmas individuales (eso entra en una fase posterior, módulo de incidencia distributiva).

### Variables endógenas (output del modelo)

| Variable | Símbolo | Unidad |
|---|---|---|
| PIB real | Y | Var. % anual |
| PIB nominal | Y_n | Billones CLP |
| Recaudación tributaria | T | Billones CLP |
| Gasto público | G | Billones CLP |
| Balance fiscal efectivo | B = T − G | % del PIB |
| Balance cíclicamente ajustado | B* | % del PIB |
| Deuda bruta gobierno central | D | % del PIB |
| Inversión privada (FBKF) | I_p | Var. % anual |
| Inflación | π | Var. % anual |
| Brecha del producto | y_gap | % |

### Variables exógenas (input — palancas de política)

| Política | Variable | Rango razonable |
|---|---|---|
| Tasa IVA | τ_IVA | 15–25% |
| Impuesto Primera Categoría | τ_IDPC | 18–35% |
| Impuesto Global Complementario (tramo máximo) | τ_IGC | 30–50% |
| Royalty/Imp. específico minería | τ_ROY | 0–15% (sobre operacional) |
| Gasto en consumo de gobierno | ΔG_c | Δ% PIB |
| Gasto en inversión pública | ΔG_i | Δ% PIB |
| Transferencias monetarias | ΔTR | Δ% PIB |
| Tasa de Política Monetaria | TPM | 0,5–12% |
| Reasignación entre ministerios | ΔG_min(j) | Billones CLP |

---

## 2. Parámetros base 2026 (línea base oficial)

Fuente: DIPRES, Informe de Finanzas Públicas 4T 2025 (febrero 2026) y Ley 21.796.

| Parámetro | Valor | Fuente |
|---|---|---|
| PIB nominal 2026 estimado | $353,3 billones CLP | IFP 4T25, DIPRES |
| PIB tendencial no minero 2026 | 2,6% | Comité Consultivo PIB No Minero 2025 |
| PIB tendencial 2026–2030 promedio | 2,1% no minero / 2,2% total | Comité Consultivo + Banco Central |
| Crecimiento PTF tendencial | 0,35% anual | Comité Consultivo 2025 |
| Participación trabajo en PIB (α) | 0,5 | Banco Central, Recuadro V.1 IPoM |
| Gasto público total 2026 | $85,8 billones (23,8% PIB) | IFP 4T25 |
| Ingresos efectivos 2026 | $79,2 billones (22,0% PIB) | IFP 4T25 |
| Ingresos estructurales 2026 | $76,2 billones (21,2% PIB) | IFP 4T25 |
| Déficit efectivo 2026 proyectado | 1,8% PIB | IFP 4T25 |
| Déficit cíclicamente ajustado 2026 | 2,7% PIB | IFP 4T25 |
| Deuda bruta 2026 (proyectada) | 43,2% PIB ($152,6 bn) | IFP 4T25 |
| Meta deuda prudente | 45% PIB | Decreto 542/2025 Hacienda |
| Tasa Política Monetaria | 4,5% | Banco Central, dic 2025 |
| TPM neutral | 3,75–4,75% nominal | IPoM Diciembre 2025 |
| Tipo de cambio supuesto presupuesto | $941/USD | IFP 4T25 |
| Precio referencia cobre | USc$438/lb | Comité Cobre, julio 2025 |
| Tasa IVA | 19% | DL 825 |
| Tasa IDPC (régimen general) | 27% | Ley sobre Impuesto a la Renta |
| Tasa IDPC (Pyme régimen 14D) | 12,5% (2025, transitoria) | SII |
| IVA participación en recaudación tributaria | ~50% (~40% recaudación total) | DIPRES |
| Renta participación en recaudación tributaria | ~40% | DIPRES |
| Recaudación corporativa (IDPC) | 4,5% PIB (vs 6,4% OCDE) | Hacienda, 2026 |

### Brecha de cumplimiento tributario (Jorratt para SII, 2024)

| Impuesto | Brecha (% PIB) | Tasa de incumplimiento |
|---|---|---|
| IVA | 1,8% | 18,4% |
| Primera Categoría | 4,7% | 51,4% |
| **Total** | **6,5%** | — |

Este es el universo de recaudación adicional teóricamente capturable por fiscalización, sin tocar tasas.

---

## 3. Sistema de ecuaciones del modelo

### 3.1 PIB tendencial (función de producción Cobb-Douglas)

ΔY_tend = ΔPTF + α · ΔL + (1 − α) · ΔK

donde α = 0,5 (BCCh). Esto se usa para descomponer en línea base; las simulaciones de política perturban este vector.

### 3.2 PIB efectivo (con efecto cíclico)

ΔY_t = ΔY_tend + multiplicadores · shocks_políticos + ε

Los **multiplicadores fiscales** son los hallazgos centrales de Fornero, Guerra-Salas y Pérez (2019, Banco Central de Chile):

| Componente del gasto | Multiplicador estimado | Aplicación |
|---|---|---|
| Gasto total agregado | ≈ 1,0 | Default si no se desagrega |
| Consumo de gobierno | ≈ 2,0 | Δ en compras y remuneraciones del Estado |
| Inversión pública | ≈ 2,0 | Δ en FBKF gobierno (infraestructura, MOP) |
| Transferencias | < 1,0 (≈ 0,7) | Subsidios, transferencias directas |

**Implementación**: si la política agrega 1% del PIB en inversión pública, ΔY ≈ +2,0% (efecto pico, decae a 0 en ~3 años).

### 3.3 Recaudación tributaria

La elasticidad clave es la elasticidad recaudación-PIB. Hay dos estimaciones de referencia para Chile:

| Categoría | Elasticidad (Rodríguez/Escobar/Jorratt 2009, oficial DIPRES) | Elasticidad (Cerda et al. 2019) |
|---|---|---|
| Impuestos directos (Renta) | 1,63 | 1,83–1,90 |
| Impuestos indirectos (IVA) | 1,04 | 1,24–1,40 |

**Recomendación**: usar Rodríguez et al. para línea base (es la que usa DIPRES en sus proyecciones oficiales) y Cerda et al. como escenario alternativo. La diferencia material aparece en proyecciones >3 años.

**Cambio de tasa** (no de base):
- ΔT_IVA ≈ (Δτ_IVA / τ_IVA) · T_IVA_base · (1 − evasión) · ajuste_consumo
- Cada +1pp IVA ≈ +$1,6 billones (sobre base $30 bn IVA)
- ΔT_IDPC ≈ Δτ_IDPC · base_imponible · ajuste_inversión
- Cada −1pp IDPC ≈ −0,13% PIB recaudación (Hacienda, 2026)

### 3.4 Inversión privada (sensibilidad al impuesto corporativo)

Δ%I_p = ε_I · Δτ_IDPC

con **elasticidad ε_I = −0,5** (SOFOFA, basada en Comisión Marfán 2023). Esto significa que una rebaja de 4pp del IDPC genera un aumento de ~14,8% en FBKF (sobre base US$91.000 millones, +US$6.700 millones en 4 años).

**Efecto en PIB de largo plazo** (Comisión Marfán):
- Cada −1pp IDPC → +0,65% PIB en nivel, distribuido a 10 años
- Cada +1pp PIB → +US$570 millones ingresos fiscales adicionales

**Cuidado con curva de Laffer**: la evidencia chilena e internacional sugiere que Chile **no** está en el lado derecho. La rebaja del IDPC no se autofinancia sin compensaciones (Hacienda, 2026, basado en Tax Cuts and Jobs Act 2017 EE.UU.).

### 3.5 Servicio de la deuda

Costo intereses_t = D_{t−1} · r_promedio_t
donde r_promedio_t es un promedio ponderado de TPM nominal (deuda interna) y tasas internacionales (deuda externa, ~40% del stock).

Regla de pulgar: cada +100pb TPM → +0,4% PIB en intereses acumulados a 5 años.

### 3.6 Acumulación de deuda

D_t = D_{t−1} + (G_t − T_t) − seignorage + Δ tipo de cambio · D_externa

### 3.7 Curva de Phillips (inflación)

π_t = π^e + φ · y_gap_t + θ · π_importada + ε

donde:
- φ ≈ 0,15 (sensibilidad inflación a brecha producto, Chile post-2010)
- π_importada ligada a tipo de cambio y precio internacional commodities

### 3.8 Brecha del producto

y_gap_t = (Y_t − Y_tend_t) / Y_tend_t

Cierra naturalmente en ~2 años si no hay nuevos shocks. La regla de Taylor del BCCh implícita reacciona a y_gap y a (π − meta).

---

## 4. Submodelos por tipo de política

### 4.1 Política tributaria

**Inputs**: τ_IVA, τ_IDPC, τ_IGC, τ_ROY, fiscalización (cierre de brecha).

**Mecanismo**:
1. Calcular Δrecaudación estática (sólo cambio de tasa, base constante)
2. Aplicar elasticidades de comportamiento (consumo cae si sube IVA, inversión cae si sube IDPC)
3. Recalcular base imponible ajustada
4. Computar recaudación dinámica
5. Si cambia inversión, alimentar a 3.4 → afecta PIB futuro → afecta base futura (loop)

**Limitación honesta**: no modelamos efectos de equilibrio general completo. Las elasticidades son parciales.

### 4.2 Reasignación de gasto

**Inputs**: ΔG_min(j) para cada ministerio j, sujeto a Σ ΔG_min(j) = 0 (suma cero) o relajando con financiamiento.

**Mecanismo**:
1. Aplicar multiplicador correspondiente según el tipo de gasto (consumo, inversión, transferencia)
2. Distintos ministerios tienen mezclas distintas. Ejemplo (calibrar caso por caso):
   - MOP: 80% inversión / 20% consumo → multiplicador ponderado ~1,8
   - Salud: 30% inversión / 70% consumo → ~2,0
   - Trabajo y Previsión: 90% transferencias → ~0,7
3. Sumar impactos sectoriales y agregar

**Importante**: este modelo trata el corto-medio plazo. Los impactos de largo plazo de educación o salud sobre productividad (PTF) son canales separados que requieren modelación independiente (efecto sobre años de escolaridad, esperanza de vida, etc.).

### 4.3 Política monetaria

**Inputs**: TPM (la herramienta), expectativa de inflación, regla de Taylor.

**Mecanismo**:
1. ΔTPM → Δ tasas de mercado (con pass-through ~0,7 a 1 año, ~1,0 a 2 años)
2. Δ tasas → Δ consumo (elasticidad -0,3) y Δ inversión (elasticidad -0,5)
3. Δ demanda agregada → Δ brecha producto → Δ inflación (vía Phillips)
4. Δ TPM → Δ costo deuda interna (directo)
5. Δ TPM (frente a tasas externas) → Δ tipo de cambio → Δ inflación importada + Δ deuda externa en CLP

**Nota**: en Chile el Banco Central es **autónomo constitucionalmente**. En el panel esto se trata como simulación contrafactual ("¿qué pasaría si la TPM fuera X?"), no como palanca real del Ejecutivo.

### 4.4 Reformas estructurales

Las reformas (pensiones, salud, regulatorias) afectan el **PIB tendencial**, no el cíclico. El canal típico es vía PTF o vía participación laboral.

**Ejemplo Reforma de Pensiones (Ley 21.735, 2025)**:
- Aumenta cotización del empleador en 6pp gradualmente
- Costo fiscal: 1,2% PIB (financiado por Ley Cumplimiento Tributario)
- Efecto positivo en PIB tendencial: ~0,1pp/año en 5 años (vía ahorro forzoso + mercado de capitales)

**Ejemplo Ley Marco de Permisos Sectoriales (Ley 21.770)**:
- Reduce barrera regulatoria a inversión
- Comité de Expertos sobre Espacio Fiscal y Crecimiento Tendencial (2023) estimó impacto en PTF
- Efecto estimado en PIB tendencial: +0,2 a +0,3pp/año en 5 años

Estas se modelan como **shocks permanentes a ΔPTF o a ΔL**.

---

## 5. Fuentes de datos para alimentación automática

| Fuente | Variables | Acceso | Frecuencia |
|---|---|---|---|
| DIPRES — Base presupuesto | Gasto por partida/capítulo/programa/ítem | XLS y PDF en dipres.gob.cl | Anual + ejecución mensual |
| DIPRES — IFP (4 al año) | Ingresos, gastos, deuda, balance estructural | PDF + datasets | Trimestral |
| Banco Central — BDE | PIB, IPC, TPM, tipo de cambio, deuda externa | API SDMX y Web (si3.bcentral.cl) | Mensual/Trimestral |
| Banco Central — IPoM | Proyecciones macro | PDF | Trimestral |
| SII — Estadísticas tributarias | Recaudación por impuesto, contribuyentes por tramo | XLS en sii.cl | Mensual + anual detallado |
| Cochilco | Producción minera, precio cobre | API | Mensual |
| INE — Casen | Datos distributivos (deciles, pobreza) | Microdatos | Bianual |
| Consejo Fiscal Autónomo | Documentos de trabajo, elasticidades actualizadas | PDF cfachile.cl | Variable |

---

## 6. Limitaciones honestas del modelo v1

1. **No es DSGE completo**: no captura todos los efectos de equilibrio general ni expectativas racionales endógenas. Los resultados son indicativos.
2. **Coeficientes promedio histórico**: las elasticidades pueden no ser estables. Cambios estructurales (ej. digitalización, demografía) modifican parámetros.
3. **No micro-fundado a nivel hogar**: el módulo de incidencia distributiva requiere desarrollo separado con microdatos Casen.
4. **Sector externo simplificado**: el tipo de cambio se trata como cuasi-exógeno influido por TPM y precio del cobre, pero no hay modelación detallada de cuenta corriente.
5. **Sin sector financiero detallado**: no modela transmisión bancaria, mercado de capitales, riesgo soberano explícitamente.
6. **Multiplicadores fiscales de Fornero et al. (2019)** se estimaron con datos pre-pandemia. La calibración debe revisarse con datos 2020–2025.
7. **Efectos de oferta de las reformas son lentos** y mal capturados por modelos de corto plazo. Salud y educación afectan PTF con rezagos de 10–20 años.
8. **Curva de Laffer**: el modelo asume que Chile está en el lado izquierdo (subir impuestos sube recaudación), consistente con evidencia, pero hay debate.

---

## 7. Plan de validación

Antes de usar el modelo para recomendaciones reales, validar con:

1. **Back-testing**: reproducir 2010–2024 partiendo del año base 2010 y comparar predicciones con observado.
2. **Pruebas de sanidad**: rebaja IDPC 4pp debe dar resultados consistentes con Marfán (+2,6% PIB largo plazo); subir IVA 1pp debe dar +$1,6 bn recaudación.
3. **Análisis de sensibilidad**: cambiar cada elasticidad ±30% y ver si conclusiones se mantienen.
4. **Revisión por panel**: someter el modelo a revisión de economistas (CLAPES UC, CEP, Espacio Público, LyD, CFA) antes de salir a usuarios externos.
5. **Comparación con modelos oficiales**: contrastar con simulaciones publicadas por Hacienda (Informe de Estadísticas Tributarias) y por Banco Central (IPoM).

---

## 8. Roadmap de implementación técnica

| Fase | Objetivo | Entregable |
|---|---|---|
| 0. Spec | Este documento | ✓ |
| 1. Núcleo numérico | Implementar ecuaciones 3.1 a 3.8 en Python | Notebook con tests unitarios |
| 2. Calibración | Cargar parámetros oficiales, hacer back-testing 2015–2024 | Reporte de fit y residuos |
| 3. ETL | Pipeline de datos DIPRES + BCCh + SII | Base de datos actualizada automáticamente |
| 4. API | Servicio que recibe vector de políticas y retorna proyecciones | Endpoint REST documentado |
| 5. Frontend | Dashboard con sliders y drill-down (ya hay prototipo v0) | Aplicación web desplegada |
| 6. Validación | Revisión externa por economistas | Reporte de validación |
| 7. Módulo distributivo | Microsimulación sobre Casen | Mapa de impacto por decil |
| 8. Producción | Despliegue público / a tomadores de decisión | Producto listo |

---

## 9. Referencias clave

**Multiplicadores fiscales en Chile**:
- Fornero, J., Guerra-Salas, J., y Pérez, C. (2019). *Multiplicadores Fiscales en Chile*. Banco Central de Chile.

**Elasticidades tributarias**:
- Rodríguez, J., Escobar, L., y Jorratt, M. (2009). *Elasticidades tributarias en Chile*. DIPRES.
- Cerda, R., Mies, V., y Salas, S. (2019). *Estimación de elasticidades de los ingresos tributarios para Chile*. CLAPES UC.
- Arend, M. et al. (2019). *Estimación de elasticidades para los ingresos fiscales no mineros del balance estructural en Chile*. Consejo Fiscal Autónomo.

**PIB tendencial**:
- Banco Central de Chile (2021). *Recuadro V.1: PIB tendencial*. IPoM Diciembre 2021.
- Comité Consultivo del PIB No Minero Tendencial (2025). Acta. DIPRES.

**Impuesto corporativo e inversión**:
- Comisión Marfán (2023). *Informe sobre reforma tributaria y crecimiento*. Ministerio de Hacienda.
- Cerda, R. y Valente, J. (2020). *Impuesto corporativo e inversión en Chile*. CLAPES UC.
- Hacienda (2026). *Informe de Estadísticas Tributarias*.

**Brecha tributaria**:
- Jorratt, M. (2024). *Estimación de la evasión tributaria en Chile, IVA y Primera Categoría*. SII.

**Marco fiscal**:
- DIPRES. *Informes de Finanzas Públicas* (trimestrales).
- Decreto 542/2025 Hacienda — Política fiscal y ancla de deuda 45% PIB.
- Consejo Fiscal Autónomo. *Documentos de trabajo* (cfachile.cl).
