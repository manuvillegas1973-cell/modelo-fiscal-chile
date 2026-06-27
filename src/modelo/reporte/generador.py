"""Generador de reporte técnico HTML autocontenido.

Produce un único archivo .html con:
  - Portada y resumen ejecutivo
  - Marco metodológico (ecuaciones clave con fuentes)
  - Proyección macroeconómica multianual
  - Análisis distributivo por quintil
  - Parámetros calibrados y supuestos
  - Métricas de backtesting
  - Referencias bibliográficas

El HTML es autocontenido: Plotly se carga vía CDN y los datos
están embebidos inline, por lo que puede abrirse sin conexión
(excepto los gráficos interactivos que requieren internet para Plotly.js).
"""

from __future__ import annotations

from datetime import date
from typing import Any

import plotly.graph_objects as go
import plotly.io as pio

from modelo import parametros as P
from modelo.calibracion.backtest import correr_backtest
from modelo.calibracion.fuentes import cargar_historico
from modelo.distributivo.incidencia import calcular_impacto as calc_dist
from modelo.distributivo import parametros as D
from modelo.politicas import EscenarioPolitica
from modelo.proyeccion import linea_base, simular
from modelo.resultados import ProyeccionMultianual


# ---------------------------------------------------------------------------
# CSS embebido
# ---------------------------------------------------------------------------

_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
    font-family: 'Segoe UI', Inter, system-ui, sans-serif;
    background: #F3F4F6;
    color: #111827;
    font-size: 14px;
    line-height: 1.6;
}
.page {
    max-width: 1100px;
    margin: 0 auto;
    padding: 32px 24px;
}
h1 { font-size: 1.8rem; font-weight: 700; color: #1E3A5F; margin-bottom: 6px; }
h2 { font-size: 1.2rem; font-weight: 700; color: #1E3A5F; margin: 28px 0 10px;
     padding-bottom: 6px; border-bottom: 2px solid #E5E7EB; }
h3 { font-size: 1rem; font-weight: 600; color: #374151; margin: 16px 0 8px; }
p  { margin-bottom: 10px; color: #374151; }
.header {
    background: linear-gradient(135deg, #1E3A5F 0%, #2563EB 100%);
    color: white;
    padding: 32px 36px;
    border-radius: 12px;
    margin-bottom: 28px;
}
.header h1 { color: white; font-size: 1.6rem; }
.header .subtitle { opacity: 0.8; font-size: 0.9rem; margin-top: 6px; }
.header .meta { margin-top: 16px; font-size: 0.82rem; opacity: 0.7;
                display: flex; gap: 24px; flex-wrap: wrap; }
.section {
    background: white;
    border-radius: 10px;
    padding: 24px 28px;
    margin-bottom: 20px;
    border: 1px solid #E5E7EB;
    box-shadow: 0 1px 3px rgba(0,0,0,.06);
}
.kpi-grid { display: grid; grid-template-columns: repeat(4,1fr); gap: 12px; margin-bottom: 20px; }
.kpi {
    background: #F9FAFB;
    border: 1px solid #E5E7EB;
    border-radius: 8px;
    padding: 14px 16px;
    text-align: center;
}
.kpi .val { font-size: 1.5rem; font-weight: 700; color: #1E3A5F; }
.kpi .val.alert { color: #DC2626; }
.kpi .val.ok    { color: #16A34A; }
.kpi .lbl { font-size: 0.72rem; color: #6B7280; margin-bottom: 2px; }
.kpi .sub { font-size: 0.68rem; color: #9CA3AF; margin-top: 2px; }
table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.82rem;
    margin-top: 12px;
}
th {
    background: #1E3A5F;
    color: white;
    padding: 9px 12px;
    text-align: center;
    font-weight: 600;
    font-size: 0.78rem;
}
td {
    padding: 8px 12px;
    text-align: center;
    border-bottom: 1px solid #E5E7EB;
}
tr:nth-child(even) td { background: #F9FAFB; }
.eq-block {
    background: #F0F4FF;
    border-left: 4px solid #2563EB;
    padding: 12px 16px;
    border-radius: 0 8px 8px 0;
    font-family: 'Courier New', monospace;
    font-size: 0.85rem;
    margin: 8px 0 12px;
    color: #1E40AF;
    white-space: pre;
}
.ref { font-size: 0.78rem; color: #6B7280; margin-bottom: 6px; }
.ref b { color: #374151; }
.chip {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 9999px;
    font-size: 0.72rem;
    font-weight: 600;
}
.chip.green { background: #D1FAE5; color: #065F46; }
.chip.red   { background: #FEE2E2; color: #991B1B; }
.chip.blue  { background: #DBEAFE; color: #1E40AF; }
.warning {
    background: #FEF3C7;
    border: 1px solid #FCD34D;
    border-radius: 6px;
    padding: 10px 14px;
    font-size: 0.75rem;
    color: #92400E;
    margin-top: 20px;
}
.graph-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
footer {
    text-align: center;
    font-size: 0.72rem;
    color: #9CA3AF;
    margin-top: 28px;
    padding-top: 16px;
    border-top: 1px solid #E5E7EB;
}
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fig_html(fig: go.Figure) -> str:
    """Convierte una figura Plotly a HTML sin scripts adicionales."""
    return pio.to_html(
        fig,
        full_html=False,
        include_plotlyjs=False,  # ya lo cargamos una vez en el <head>
        config={"displayModeBar": False},
    )


def _row_color(val: float, umbral_rojo: float, mayor_es_malo: bool = True) -> str:
    if mayor_es_malo:
        return "#FEE2E2" if val > umbral_rojo else "#D1FAE5"
    return "#D1FAE5" if val > umbral_rojo else "#FEE2E2"


def _tabla_proyeccion(pm: ProyeccionMultianual, lb: ProyeccionMultianual) -> str:
    cabecera = ["Año", "PIB real Δ%", "PIB nom. (bn)", "Recaudación (bn)",
                "Gasto (bn)", "Balance % PIB", "Deuda % PIB", "Inflación %"]
    filas_html = ""
    for a, b in zip(pm.anios, lb.anios):
        delta_deuda = a.deuda_pib - b.deuda_pib
        color_deuda = "#FEE2E2" if a.deuda_pib > 45 else "#D1FAE5"
        filas_html += f"""
        <tr>
          <td><b>{a.anio}</b></td>
          <td>{a.pib_real_var:.2f}%</td>
          <td>{a.pib_nominal:.1f}</td>
          <td>{a.recaudacion:.1f}</td>
          <td>{a.gasto:.1f}</td>
          <td>{a.balance_efectivo_pib:.1f}%</td>
          <td style="background:{color_deuda}">{a.deuda_pib:.1f}% ({delta_deuda:+.1f}pp)</td>
          <td>{a.inflacion:.1f}%</td>
        </tr>"""
    return f"""
    <table>
      <thead><tr>{''.join(f'<th>{c}</th>' for c in cabecera)}</tr></thead>
      <tbody>{filas_html}</tbody>
    </table>"""


def _tabla_dist(res: Any) -> str:
    ingreso_q = list(D.INGRESO_BASE_Q * 12 * D.N_HOGARES_Q / 1e9)
    cab = ["Quintil", "Δ Ingreso disp. (%)", "Δ Ing. disp. (miles CLP/mes)",
           "Efecto IVA (%)", "Efecto IDPC (%)", "Efecto Transf. (%)"]
    filas = ""
    for q in res.quintiles:
        ing = ingreso_q[q.quintil - 1]
        pct = q.delta_ingreso_disponible_pct
        color = "#D1FAE5" if pct >= 0 else "#FEE2E2"
        filas += f"""
        <tr>
          <td><b>Q{q.quintil}</b></td>
          <td style="background:{color}">{pct:+.2f}%</td>
          <td>{q.delta_ingreso_disponible_abs:+.4f}</td>
          <td>{q.contribucion_iva / ing * 100:+.3f}%</td>
          <td>{q.contribucion_idpc / ing * 100:+.3f}%</td>
          <td>{q.contribucion_transferencias / ing * 100:+.3f}%</td>
        </tr>"""
    return f"""
    <table>
      <thead><tr>{''.join(f'<th>{c}</th>' for c in cab)}</tr></thead>
      <tbody>{filas}</tbody>
    </table>"""


def _tabla_params() -> str:
    filas = [
        ("PIB nominal 2026 (bn CLP)", f"{P.PIB_NOMINAL_2026:.1f}", "DIPRES IFP 4T25"),
        ("Gasto/PIB 2026", f"{P.GASTO_PIB_2026 * 100:.1f}%", "DIPRES IFP 4T25"),
        ("Ingresos/PIB 2026", f"{P.INGRESOS_PIB_2026 * 100:.1f}%", "DIPRES IFP 4T25"),
        ("Deuda/PIB 2026", f"{P.DEUDA_PIB_2026 * 100:.1f}%", "DIPRES IFP 4T25"),
        ("Mult. inversión pública", f"{P.MULT_INVERSION_PUB:.1f}", "Fornero et al. (2019)"),
        ("Mult. consumo gobierno", f"{P.MULT_CONSUMO_GOB:.1f}", "Fornero et al. (2019)"),
        ("Mult. transferencias", f"{P.MULT_TRANSFERENCIAS:.1f}", "Fornero et al. (2019)"),
        ("Δ Recaud. IVA por 1pp (bn CLP)", f"{P.DELTA_T_IVA_POR_PP:.2f}", "Hacienda 2026"),
        ("Δ Recaud. IDPC por 1pp (% PIB)", f"{P.DELTA_T_IDPC_POR_PP * 100:.2f}%", "Hacienda 2026"),
        ("Brecha IVA (% PIB)", f"{P.BRECHA_IVA_PIB * 100:.1f}%", "Jorratt (2024) SII"),
        ("Brecha IDPC (% PIB)", f"{P.BRECHA_IDPC_PIB * 100:.1f}%", "Jorratt (2024) SII"),
        ("Brecha total (% PIB)", f"{P.BRECHA_TOTAL_PIB * 100:.1f}%", "Jorratt (2024) SII"),
        ("Elasticidad inv. privada/IDPC", f"{P.ELAS_INV_IDPC:.2f}", "Comisión Marfán (2023)"),
        ("φ Phillips (brecha→inflación)", f"{P.PHI_PHILLIPS:.2f}", "Calibración BCCh"),
        ("Gini base (CASEN 2022)", f"{D.GINI_BASE:.3f}", "MDS CASEN 2022"),
    ]
    filas_html = "".join(
        f"<tr><td>{n}</td><td><b>{v}</b></td><td>{f}</td></tr>"
        for n, v, f in filas
    )
    return f"""
    <table>
      <thead><tr><th>Parámetro</th><th>Valor</th><th>Fuente</th></tr></thead>
      <tbody>{filas_html}</tbody>
    </table>"""


# ---------------------------------------------------------------------------
# Función principal
# ---------------------------------------------------------------------------

def generar_reporte(
    escenario: EscenarioPolitica,
    horizonte: int = 6,
) -> str:
    """Genera el reporte técnico completo como string HTML.

    Parameters
    ----------
    escenario:
        Escenario de política activo en el dashboard.
    horizonte:
        Años de proyección a incluir en el reporte.

    Returns
    -------
    str
        HTML completo, listo para guardar como .html o enviarse como descarga.
    """
    hoy = date.today().strftime("%d de %B de %Y")

    # ── Proyecciones ────────────────────────────────────────────────────────
    lb  = linea_base(anios=horizonte)
    sim = simular(escenario, anios=horizonte)

    ult_lb  = lb.anios[-1]
    ult_sim = sim.anios[-1]

    pib_delta = sum(a.pib_real_var for a in sim.anios) - sum(a.pib_real_var for a in lb.anios)
    rec_delta = sum(a.recaudacion  for a in sim.anios) - sum(a.recaudacion  for a in lb.anios)

    # ── Distributivo ────────────────────────────────────────────────────────
    res_dist = calc_dist(escenario)

    # ── Backtesting ─────────────────────────────────────────────────────────
    try:
        hist  = cargar_historico(2015, 2024)
        bt    = correr_backtest(hist, 2015, 2021)
        bt_ok = True
    except Exception:
        bt_ok = False

    # ── Gráficos ────────────────────────────────────────────────────────────
    anios_sim = [a.anio for a in sim.anios]
    anios_lb  = [a.anio for a in lb.anios]

    def _linea(campo: str, titulo: str) -> go.Figure:
        # Todos los campos ya están en unidades de display (%, bn CLP, etc.)
        y_sim = [getattr(a, campo) for a in sim.anios]
        y_lb  = [getattr(a, campo) for a in lb.anios]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=anios_sim, y=y_sim, name="Escenario", line={"color": "#2563EB", "width": 2}))
        fig.add_trace(go.Scatter(x=anios_lb,  y=y_lb,  name="Línea base", line={"color": "#9CA3AF", "width": 2, "dash": "dot"}))
        fig.update_layout(
            title=titulo, height=240,
            margin={"t": 36, "b": 24, "l": 36, "r": 10},
            plot_bgcolor="white", paper_bgcolor="white",
            legend={"orientation": "h", "y": -0.3, "font": {"size": 10}},
            font={"size": 11},
        )
        return fig

    fig_pib    = _linea("pib_real_var",        "PIB real Δ% anual")
    fig_deuda  = _linea("deuda_pib",            "Deuda/PIB (%)")
    fig_bal    = _linea("balance_efectivo_pib", "Balance fiscal % PIB")
    fig_rec    = _linea("recaudacion",           "Recaudación (bn CLP)")

    delta_pct_dist = [q.delta_ingreso_disponible_pct for q in res_dist.quintiles]
    fig_dist = go.Figure(go.Bar(
        x=["Q1", "Q2", "Q3", "Q4", "Q5"],
        y=delta_pct_dist,
        marker_color=["#16A34A" if v >= 0 else "#DC2626" for v in delta_pct_dist],
        text=[f"{v:+.2f}%" for v in delta_pct_dist],
        textposition="outside",
    ))
    fig_dist.update_layout(
        title="Impacto distributivo: Δ ingreso disponible (%)", height=240,
        margin={"t": 36, "b": 24, "l": 36, "r": 10},
        plot_bgcolor="white", paper_bgcolor="white",
        showlegend=False, font={"size": 11},
    )
    fig_dist.add_hline(y=0, line_dash="dot", line_color="#9CA3AF")

    # ── Chips y estados ─────────────────────────────────────────────────────
    chip_prog = ('<span class="chip green">Progresivo</span>' if res_dist.es_progresivo
                 else '<span class="chip red">Regresivo</span>')
    chip_deuda = ('<span class="chip red">Supera meta 45%</span>'
                  if ult_sim.deuda_pib > 45 else '<span class="chip green">Bajo meta 45%</span>')

    # ── Descripción del escenario ─────────────────────────────────────────
    t = escenario.tributaria
    g = escenario.gasto
    desc_esc = f"""
    IVA: {t.tasa_iva * 100:.1f}% &nbsp;|&nbsp;
    IDPC: {t.tasa_idpc * 100:.1f}% &nbsp;|&nbsp;
    Cierre brecha IVA: {t.cierre_brecha_iva * 100:.0f}% &nbsp;|&nbsp;
    Cierre brecha IDPC: {t.cierre_brecha_idpc * 100:.0f}% &nbsp;|&nbsp;
    Δ Consumo Gob: {g.delta_consumo_gob_pib * 100:+.2f}pp PIB &nbsp;|&nbsp;
    Δ Inv. Pública: {g.delta_inversion_publica_pib * 100:+.2f}pp PIB &nbsp;|&nbsp;
    Δ Transferencias: {g.delta_transferencias_pib * 100:+.2f}pp PIB
    """

    # ── Backtesting section ───────────────────────────────────────────────
    if bt_ok:
        filas_bt = "".join(
            f"<tr><td>{v}</td><td>{m.rmse:.4f}</td><td>{m.mae:.4f}</td><td>{m.r2:.4f}</td></tr>"
            for v, m in bt.metricas.items()
        )
        bt_html = f"""
        <table>
          <thead><tr><th>Variable</th><th>RMSE</th><th>MAE</th><th>R²</th></tr></thead>
          <tbody>{filas_bt}</tbody>
        </table>
        <p style="margin-top:10px;font-size:0.78rem;color:#6B7280">
          Muestra: {bt.anio_ini}–{bt.anio_fin} (in-sample). Horizonte: línea base sin intervención vs datos DIPRES/BCCh.
        </p>"""
    else:
        bt_html = "<p style='color:#6B7280'>Datos históricos no disponibles para backtesting.</p>"

    # ── Ensamblado HTML ──────────────────────────────────────────────────────
    plotly_cdn = '<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>'

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Reporte Técnico — Modelo Macro-Fiscal Chile</title>
  {plotly_cdn}
  <style>{_CSS}</style>
</head>
<body>
<div class="page">

  <!-- PORTADA -->
  <div class="header">
    <div style="font-size:0.78rem;opacity:.6;margin-bottom:6px">REPORTE TÉCNICO</div>
    <h1>Modelo Macro-Fiscal Semi-Estructural — Chile</h1>
    <div class="subtitle">
      Panel de Simulación de Políticas Públicas · Escenario: <b>{escenario.nombre}</b>
    </div>
    <div class="meta">
      <span>📅 Fecha: {hoy}</span>
      <span>📊 Horizonte: {horizonte} años ({lb.anios[0].anio}–{lb.anios[-1].anio})</span>
      <span>🏛 Línea base: DIPRES IFP 4T25</span>
      <span>🇨🇱 Fase 7 — Validación externa</span>
    </div>
  </div>

  <!-- PARÁMETROS DEL ESCENARIO -->
  <div class="section">
    <h2>Parámetros del Escenario Simulado</h2>
    <p style="font-size:0.85rem;color:#374151">{desc_esc}</p>
  </div>

  <!-- RESUMEN EJECUTIVO -->
  <div class="section">
    <h2>Resumen Ejecutivo</h2>
    <div class="kpi-grid">
      <div class="kpi">
        <div class="lbl">ΔPIB acumulado vs base</div>
        <div class="val {'ok' if pib_delta >= 0 else 'alert'}">{pib_delta:+.2f}pp</div>
        <div class="sub">Suma diferencias {horizonte} años</div>
      </div>
      <div class="kpi">
        <div class="lbl">Deuda/PIB año final</div>
        <div class="val {'alert' if ult_sim.deuda_pib > 45 else 'ok'}">{ult_sim.deuda_pib:.1f}%</div>
        <div class="sub">Meta prudente: 45% · {chip_deuda}</div>
      </div>
      <div class="kpi">
        <div class="lbl">Balance fiscal año final</div>
        <div class="val {'alert' if ult_sim.balance_efectivo_pib < -3 else 'ok'}">{ult_sim.balance_efectivo_pib:.1f}%</div>
        <div class="sub">Base: {ult_lb.balance_efectivo_pib:.1f}% PIB</div>
      </div>
      <div class="kpi">
        <div class="lbl">ΔRecaudación acumulada</div>
        <div class="val {'ok' if rec_delta >= 0 else 'alert'}">{rec_delta:+.1f} bn</div>
        <div class="sub">Billones CLP · {horizonte} años</div>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:8px">
      <div class="kpi">
        <div class="lbl">Gini escenario</div>
        <div class="val">{res_dist.gini_escenario:.4f}</div>
        <div class="sub">Base CASEN 2022: {D.GINI_BASE:.3f} · ΔGini = {res_dist.delta_gini:+.4f}</div>
      </div>
      <div class="kpi">
        <div class="lbl">Efecto redistributivo</div>
        <div class="val {'ok' if res_dist.es_progresivo else 'alert'}">
          {'Progresivo' if res_dist.es_progresivo else 'Regresivo'}
        </div>
        <div class="sub">Q{res_dist.quintil_mas_beneficiado} más beneficiado · {chip_prog}</div>
      </div>
    </div>
  </div>

  <!-- MARCO METODOLÓGICO -->
  <div class="section">
    <h2>Marco Metodológico</h2>
    <p>El modelo es semi-estructural de equilibrio parcial, estimado sobre datos anuales
    de Chile 2010–2024. Combina un bloque fiscal (multiplicadores del gasto), un bloque
    tributario (elasticidades de recaudación), una Curva de Phillips para inflación y una
    ecuación de acumulación de deuda.</p>

    <h3>1. Crecimiento del PIB</h3>
    <div class="eq-block">ΔY_t = ΔY*_t + m_G·ΔG_t + m_I·ΔI_t + m_T·ΔTr_t + φ_PTF·ΔPTF_t</div>
    <p>donde ΔY*_t es el crecimiento tendencial, m_G, m_I, m_T son multiplicadores
    de consumo de gobierno, inversión pública y transferencias. Fuente: Fornero, Lozano &
    Matus (2019).</p>

    <h3>2. Recaudación tributaria</h3>
    <div class="eq-block">ΔRec_t = ε_IVA·(Δτ_IVA + Δc_IVA·b_IVA)·Y_t + ε_IDPC·Δτ_IDPC·Y_t</div>
    <p>ε_IVA = 1,6 bn CLP por punto porcentual. ε_IDPC = 0,13% PIB por pp.
    b_IVA, b_IDPC son las brechas de cumplimiento (Jorratt 2024, SII).</p>

    <h3>3. Curva de Phillips</h3>
    <div class="eq-block">π_t = π*_t + φ·(Y_t - Y*_t)/Y*_t + ψ·(π_{{t-1}} - π*_{{t-1}})</div>
    <p>φ = {P.PHI_PHILLIPS:.2f} (calibrado sobre serie BCCh 2010–2024).
    π* = meta de inflación BCCh = 3%.</p>

    <h3>4. Inversión privada</h3>
    <div class="eq-block">ΔFBKFp_t = η·(Δτ_IDPC/τ_IDPC)</div>
    <p>η = {P.ELAS_INV_IDPC:.2f} (elasticidad, Comisión Marfán 2023). Efecto en nivel
    de PIB a 10 años: +{P.DELTA_PIB_LARGO_POR_PP_IDPC * 100:.2f}pp por cada −1pp de IDPC.</p>

    <h3>5. Dinámica de deuda</h3>
    <div class="eq-block">d_t = d_{{t-1}}·(1 + r_t)/(1 + g_t) - sp_t</div>
    <p>donde d = deuda/PIB, r = tasa de interés real, g = crecimiento real, sp = superávit
    primario. Meta prudente: d ≤ 45% PIB.</p>

    <h3>6. Incidencia distributiva (primer orden)</h3>
    <div class="eq-block">Δy_q = -ΔRec_IVA·α_IVA_q - ΔRec_IDPC·α_IDPC_q
        + ΔTr·α_Tr_q + ΔG·α_G_q + ΔI·α_I_q</div>
    <p>α_i_q = fracción del instrumento i soportada/recibida por el quintil q.
    Fuentes de incidencia: Jorratt (2010/2024), DIPRES (2023), Comisión Marfán (2023).
    Cambio en Gini calculado a partir de curva de Lorenz discreta.</p>
  </div>

  <!-- PROYECCIÓN MACROECONÓMICA -->
  <div class="section">
    <h2>Proyección Macroeconómica</h2>
    <div class="graph-grid">
      {_fig_html(fig_pib)}
      {_fig_html(fig_deuda)}
      {_fig_html(fig_bal)}
      {_fig_html(fig_rec)}
    </div>
    <h3 style="margin-top:18px">Tabla año a año — Escenario vs Línea Base</h3>
    {_tabla_proyeccion(sim, lb)}
  </div>

  <!-- IMPACTO DISTRIBUTIVO -->
  <div class="section">
    <h2>Análisis Distributivo</h2>
    <p>Incidencia de primer orden sobre ingreso disponible de los hogares por quintil
    (CASEN 2022). Sin efectos de comportamiento (elasticidades de oferta/demanda).</p>
    <div style="max-width:600px;margin:0 auto 12px">
      {_fig_html(fig_dist)}
    </div>
    {_tabla_dist(res_dist)}
  </div>

  <!-- PARÁMETROS CALIBRADOS -->
  <div class="section">
    <h2>Parámetros Calibrados y Supuestos</h2>
    {_tabla_params()}
  </div>

  <!-- BACKTESTING -->
  <div class="section">
    <h2>Backtesting del Modelo (2015–2021)</h2>
    <p>Evaluación in-sample de la línea base contra datos observados de DIPRES y BCCh.</p>
    {bt_html}
  </div>

  <!-- REFERENCIAS -->
  <div class="section">
    <h2>Referencias Bibliográficas</h2>
    <p class="ref"><b>Fornero, J., Lozano, I. & Matus, M. (2019).</b>
      «Multiplicadores fiscales en Chile: una estimación bayesiana».
      <i>Estudios Económicos Estadísticos</i> N°139, Banco Central de Chile.</p>
    <p class="ref"><b>Rodríguez, J., Tokman, C. & Vega, A. (2009).</b>
      «Structural Balance Policy in Chile».
      <i>OECD Journal on Budgeting</i> 9(3).</p>
    <p class="ref"><b>Jorratt, M. (2024).</b>
      «Estimación de la evasión tributaria en Chile».
      Servicio de Impuestos Internos, Documento Técnico.</p>
    <p class="ref"><b>Comisión Marfán (2023).</b>
      «Informe final de la Comisión para la Reforma Tributaria».
      Ministerio de Hacienda, Santiago.</p>
    <p class="ref"><b>DIPRES (2023).</b>
      «Informe de Finanzas Públicas — 4° Trimestre 2025».
      Dirección de Presupuestos, Ministerio de Hacienda.</p>
    <p class="ref"><b>MDS (2022).</b>
      «Encuesta de Caracterización Socioeconómica Nacional — CASEN 2022».
      Ministerio de Desarrollo Social y Familia.</p>
  </div>

  <div class="warning">
    ⚠ Este reporte es de carácter técnico e indicativo. Los resultados corresponden a
    simulaciones de equilibrio parcial de primer orden y no constituyen proyecciones
    oficiales del Gobierno de Chile. Los multiplicadores y elasticidades son estimaciones
    basadas en literatura académica y pueden diferir de estimaciones del BCCh o DIPRES.
  </div>

  <footer>
    Generado automáticamente por el Panel de Simulación de Políticas Públicas — Chile · {hoy}<br>
    Modelo macro-fiscal semi-estructural · Fase 7 · Validación externa
  </footer>

</div>
</body>
</html>"""

    return html
