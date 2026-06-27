"""Generador de reporte HTML de calibración y back-testing."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from modelo.calibracion.backtest import MetricasVariable, ResultadoBacktest

# ---------------------------------------------------------------------------
# Plantilla HTML inline (sin dependencia de archivos externos)
# ---------------------------------------------------------------------------

_PLANTILLA = """\
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Reporte de Calibración — Modelo Macro-Fiscal Chile</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
  :root {{
    --azul: #1E3A5F; --azul-claro: #2563EB; --gris: #6B7280;
    --fondo: #F3F4F6; --tarjeta: #fff; --borde: #E5E7EB;
    --verde: #16A34A; --rojo: #DC2626; --naranja: #D97706;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: Inter, system-ui, sans-serif; background: var(--fondo); color: #111827; }}
  header {{ background: var(--azul); color: #fff; padding: 20px 32px; }}
  header h1 {{ font-size: 1.4rem; font-weight: 700; }}
  header p {{ font-size: 0.8rem; opacity: .75; margin-top: 4px; }}
  .badge {{ display: inline-block; padding: 2px 10px; border-radius: 99px; font-size: .72rem;
            font-weight: 600; background: rgba(255,255,255,.15); margin-left: 8px; }}
  main {{ max-width: 1200px; margin: 0 auto; padding: 24px; }}
  h2 {{ font-size: 1.05rem; color: var(--azul); border-left: 3px solid var(--azul-claro);
        padding-left: 10px; margin: 28px 0 14px; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px,1fr)); gap: 12px; }}
  .kpi {{ background: var(--tarjeta); border: 1px solid var(--borde); border-radius: 10px;
          padding: 16px; box-shadow: 0 1px 3px rgba(0,0,0,.06); }}
  .kpi .label {{ font-size: .72rem; text-transform: uppercase; letter-spacing: .05em;
                 color: var(--gris); font-weight: 600; }}
  .kpi .valor {{ font-size: 1.5rem; font-weight: 700; color: var(--azul); margin: 4px 0 2px; }}
  .kpi .sub {{ font-size: .72rem; color: var(--gris); }}
  table {{ width: 100%; border-collapse: collapse; font-size: .85rem; background: var(--tarjeta);
           border-radius: 10px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,.06); }}
  th {{ background: var(--azul); color: #fff; padding: 10px 14px; text-align: left; font-weight: 600; }}
  td {{ padding: 9px 14px; border-bottom: 1px solid var(--borde); }}
  tr:last-child td {{ border-bottom: none; }}
  tr:hover td {{ background: #F9FAFB; }}
  .good {{ color: var(--verde); font-weight: 600; }}
  .warn {{ color: var(--naranja); font-weight: 600; }}
  .bad  {{ color: var(--rojo);   font-weight: 600; }}
  .plot-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
  .plot-card {{ background: var(--tarjeta); border: 1px solid var(--borde); border-radius: 10px;
                padding: 10px; box-shadow: 0 1px 3px rgba(0,0,0,.06); }}
  .alerta {{ background: #FEF3C7; border: 1px solid #FCD34D; border-radius: 8px;
             padding: 10px 14px; font-size: .8rem; margin-top: 20px; color: #92400E; }}
  footer {{ text-align: center; padding: 20px; font-size: .72rem; color: var(--gris); }}
</style>
</head>
<body>
<header>
  <h1>🇨🇱 Reporte de Calibración — Modelo Macro-Fiscal Chile
    <span class="badge">{periodo}</span>
    <span class="badge">Fuente: {fuente}</span>
  </h1>
  <p>Generado el {fecha} · Back-testing {anio_ini}–{anio_fin} · Variables: {n_vars}</p>
</header>

<main>
  <h2>Métricas globales</h2>
  <div class="kpi-grid">
    {kpis_html}
  </div>

  <h2>Métricas por variable</h2>
  {tabla_html}

  <h2>Predicho vs Observado</h2>
  <div class="plot-grid">
    {plots_obs_pred}
  </div>

  <h2>Residuos</h2>
  <div class="plot-grid">
    {plots_residuos}
  </div>

  <div class="alerta">
    ⚠ <strong>Limitación:</strong> El back-testing usa el modelo en modo "rolling one-step-ahead"
    con re-anclaje al nivel de PIB histórico. Los residuos reflejan el error de las ecuaciones
    de flujo, no el arrastre de errores de nivel. Para validación completa se recomienda
    calibrar los multiplicadores con datos 2020–2025 (post-pandemia). Ver sección 6 del documento
    de especificación.
  </div>
</main>

<footer>Modelo macro-fiscal Chile v1 · Datos: {fuente} · {fecha}</footer>
</body>
</html>
"""


def _color_r2(r2: float) -> str:
    if r2 >= 0.7:
        return "good"
    if r2 >= 0.4:
        return "warn"
    return "bad"


def _color_rmse(rmse: float, escala: float) -> str:
    ratio = rmse / escala if escala else 0
    if ratio < 0.05:
        return "good"
    if ratio < 0.15:
        return "warn"
    return "bad"


def _kpi_card(label: str, valor: str, sub: str = "") -> str:
    return f"""
    <div class="kpi">
      <div class="label">{label}</div>
      <div class="valor">{valor}</div>
      <div class="sub">{sub}</div>
    </div>"""


def _plot_obs_pred(m: MetricasVariable) -> str:
    data = json.dumps([
        {"x": m.anios, "y": m.observado, "name": "Observado",
         "type": "scatter", "mode": "lines+markers",
         "line": {"color": "#6B7280", "dash": "dot", "width": 2},
         "marker": {"size": 5}},
        {"x": m.anios, "y": m.predicho, "name": "Predicho",
         "type": "scatter", "mode": "lines+markers",
         "line": {"color": "#2563EB", "width": 2.5},
         "marker": {"size": 6}},
    ])
    layout = json.dumps({
        "title": {"text": m.nombre, "font": {"size": 13}},
        "legend": {"orientation": "h", "y": 1.12},
        "plot_bgcolor": "#F9FAFB", "paper_bgcolor": "#fff",
        "margin": {"l": 40, "r": 10, "t": 50, "b": 30},
        "hovermode": "x unified",
        "yaxis": {"gridcolor": "#E5E7EB"},
        "xaxis": {"gridcolor": "#E5E7EB"},
    })
    div_id = f"plot_op_{m.nombre}"
    return f"""
    <div class="plot-card">
      <div id="{div_id}" style="height:260px"></div>
      <script>Plotly.newPlot('{div_id}', {data}, {layout}, {{displayModeBar:false}});</script>
    </div>"""


def _plot_residuos(m: MetricasVariable) -> str:
    colores = ["#DC2626" if r > 0 else "#2563EB" for r in m.residuos]
    data = json.dumps([
        {"x": m.anios, "y": m.residuos,
         "type": "bar", "marker": {"color": colores},
         "name": "Residuo (pred − obs)"},
        {"x": [m.anios[0], m.anios[-1]], "y": [0, 0],
         "type": "scatter", "mode": "lines",
         "line": {"color": "#111827", "width": 1, "dash": "dot"},
         "showlegend": False},
    ])
    layout = json.dumps({
        "title": {"text": f"Residuos — {m.nombre}", "font": {"size": 13}},
        "plot_bgcolor": "#F9FAFB", "paper_bgcolor": "#fff",
        "margin": {"l": 40, "r": 10, "t": 50, "b": 30},
        "showlegend": False,
        "yaxis": {"gridcolor": "#E5E7EB"},
        "xaxis": {"gridcolor": "#E5E7EB"},
    })
    div_id = f"plot_res_{m.nombre}"
    return f"""
    <div class="plot-card">
      <div id="{div_id}" style="height:260px"></div>
      <script>Plotly.newPlot('{div_id}', {data}, {layout}, {{displayModeBar:false}});</script>
    </div>"""


def generar_reporte(
    resultado: ResultadoBacktest,
    ruta_salida: Path | str | None = None,
) -> Path:
    """Genera reporte HTML de calibración y lo guarda en disco.

    Args:
        resultado: Resultado del back-test.
        ruta_salida: Ruta del archivo HTML de salida. Default: reports/calibracion_YYYY-MM-DD.html

    Returns:
        Path del archivo generado.
    """
    if ruta_salida is None:
        fecha_str = datetime.now().strftime("%Y-%m-%d")
        directorio = Path(__file__).parent.parent.parent.parent / "reports"
        directorio.mkdir(exist_ok=True)
        ruta_salida = directorio / f"calibracion_{fecha_str}.html"

    ruta = Path(ruta_salida)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    metricas = resultado.metricas
    n_vars = len(metricas)
    rmse_prom = resultado.rmse_promedio

    # KPIs globales
    r2_vals = [m.r2 for m in metricas.values() if m.r2 == m.r2]
    r2_prom = sum(r2_vals) / len(r2_vals) if r2_vals else float("nan")
    n_buenas = sum(1 for r in r2_vals if r >= 0.7)

    kpis_html = (
        _kpi_card("Variables analizadas", str(n_vars), f"{resultado.anio_ini}–{resultado.anio_fin}")
        + _kpi_card("RMSE promedio", f"{rmse_prom:.3f}", "promedio entre variables")
        + _kpi_card("R² promedio", f"{r2_prom:.3f}", "1 = ajuste perfecto")
        + _kpi_card("Var. con R²≥0.7", f"{n_buenas}/{n_vars}", "umbral de ajuste aceptable")
        + _kpi_card("Fuente datos", resultado.fuente_datos, "")
    )

    # Tabla de métricas
    filas = ""
    for nombre, m in metricas.items():
        escala_ref = abs(sum(m.observado) / len(m.observado)) if m.observado else 1
        cr2 = _color_r2(m.r2)
        crmse = _color_rmse(m.rmse, escala_ref)
        filas += f"""
        <tr>
          <td><strong>{nombre}</strong></td>
          <td class="{crmse}">{m.rmse:.3f}</td>
          <td>{m.mae:.3f}</td>
          <td class="{cr2}">{m.r2:.3f}</td>
          <td>{'▲' if m.sesgo_medio > 0 else '▼'} {m.sesgo_medio:.3f}</td>
        </tr>"""

    tabla_html = f"""
    <table>
      <thead><tr><th>Variable</th><th>RMSE</th><th>MAE</th><th>R²</th><th>Sesgo medio</th></tr></thead>
      <tbody>{filas}</tbody>
    </table>"""

    # Gráficos
    plots_op = "".join(_plot_obs_pred(m) for m in metricas.values())
    plots_res = "".join(_plot_residuos(m) for m in metricas.values())

    html = _PLANTILLA.format(
        periodo=f"{resultado.anio_ini}–{resultado.anio_fin}",
        fuente=resultado.fuente_datos,
        fecha=datetime.now().strftime("%d/%m/%Y %H:%M"),
        anio_ini=resultado.anio_ini,
        anio_fin=resultado.anio_fin,
        n_vars=n_vars,
        kpis_html=kpis_html,
        tabla_html=tabla_html,
        plots_obs_pred=plots_op,
        plots_residuos=plots_res,
    )

    ruta.write_text(html, encoding="utf-8")
    return ruta
