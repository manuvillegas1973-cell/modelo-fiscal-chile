"""Dashboard Dash — Panel de simulación de políticas públicas Chile · Fase 5."""

from __future__ import annotations

import sys

sys.path.insert(0, "src")

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, callback, dash_table, dcc, html, no_update

from modelo import parametros as P
from modelo.calibracion.fuentes import cargar_historico
from modelo.politicas import (
    EscenarioPolitica,
    PoliticaGasto,
    PoliticaMonetaria,
    PoliticaTributaria,
    ReformaEstructural,
)
from modelo.distributivo.incidencia import calcular_impacto as calcular_distributivo
from modelo.proyeccion import linea_base, simular
from modelo.resultados import ProyeccionMultianual

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

COLORES = {
    "base":      "#6B7280",
    "esc1":      "#2563EB",
    "esc2":      "#D97706",
    "esc3":      "#7C3AED",
    "historico": "#9CA3AF",
    "peligro":   "#DC2626",
    "ok":        "#16A34A",
    "fondo":     "#F3F4F6",
    "tarjeta":   "#FFFFFF",
    "borde":     "#E5E7EB",
    "header":    "#1E3A5F",
}

PALETA_ESC = [COLORES["esc1"], COLORES["esc2"], COLORES["esc3"]]

# Datos históricos para contexto en gráficos
try:
    _HIST = cargar_historico(2015, 2024)
    HIST_DF = _HIST.df
except Exception:
    HIST_DF = pd.DataFrame()

_DEFAULTS = dict(
    iva=19, idpc=27, brecha_iva=0, brecha_idpc=0,
    consumo_gob=0, inv_pub=0, transferencias=0,
    tpm=4.5, ptf=0, anios=6,
)

SLIDER_STYLE = {"marginBottom": "18px"}
LABEL_STYLE  = {"fontSize": "0.82rem", "color": "#374151", "fontWeight": "600", "marginBottom": "4px"}
CARD_STYLE   = {
    "backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
    "padding": "18px", "marginBottom": "14px",
    "border": f"1px solid {COLORES['borde']}", "boxShadow": "0 1px 3px rgba(0,0,0,.06)",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _escenario_desde_sliders(
    iva: float, idpc: float, brecha_iva: float, brecha_idpc: float,
    consumo_gob: float, inv_pub: float, transferencias: float,
    tpm: float, ptf: float, nombre: str = "Escenario",
) -> EscenarioPolitica:
    return EscenarioPolitica(
        nombre=nombre,
        tributaria=PoliticaTributaria(
            tasa_iva=iva / 100,
            tasa_idpc=idpc / 100,
            cierre_brecha_iva=brecha_iva / 100,
            cierre_brecha_idpc=brecha_idpc / 100,
        ),
        gasto=PoliticaGasto(
            delta_consumo_gob_pib=consumo_gob / 100,
            delta_inversion_publica_pib=inv_pub / 100,
            delta_transferencias_pib=transferencias / 100,
        ),
        monetaria=PoliticaMonetaria(tpm=tpm / 100),
        estructural=ReformaEstructural(delta_ptf=ptf / 100),
    )


def _tarjeta_kpi(
    titulo: str, valor: str, subtitulo: str = "",
    alerta: bool = False, tip_key: str = "",
) -> html.Div:
    color_borde = COLORES["peligro"] if alerta else COLORES["borde"]
    color_valor = COLORES["peligro"] if alerta else COLORES["header"]
    titulo_children: list = [
        html.Span(titulo, style={"textTransform": "uppercase", "letterSpacing": "0.05em"}),
    ]
    if tip_key and tip_key in _TOOLTIPS_KPI:
        titulo_children.append(
            html.Span(" ⓘ", className="tip-icon tip-icon-top",
                      **{"data-tip": _TOOLTIPS_KPI[tip_key]})
        )
    return html.Div(style={
        "backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
        "padding": "14px 16px", "border": f"2px solid {color_borde}",
        "boxShadow": "0 1px 3px rgba(0,0,0,.06)",
    }, children=[
        html.P(titulo_children, style={
            "margin": "0 0 4px", "fontSize": "0.70rem", "color": "#6B7280",
            "fontWeight": "600",
        }),
        html.P(valor, style={
            "margin": "0 0 2px", "fontSize": "1.30rem", "fontWeight": "700",
            "color": color_valor, "lineHeight": "1",
        }),
        html.P(subtitulo, style={"margin": 0, "fontSize": "0.70rem", "color": "#6B7280"}),
    ])


def _fig_lineas(
    lb: ProyeccionMultianual,
    escenarios: list[tuple[str, ProyeccionMultianual]],
    campo: str,
    titulo: str,
    unidad: str = "%",
    linea_meta: float | None = None,
    campo_hist: str | None = None,
    mostrar_hist: bool = True,
) -> go.Figure:
    fig = go.Figure()

    # Datos históricos
    if mostrar_hist and campo_hist and not HIST_DF.empty and campo_hist in HIST_DF.columns:
        anios_h = list(HIST_DF.index)
        vals_h  = list(HIST_DF[campo_hist])
        fig.add_trace(go.Scatter(
            x=anios_h, y=vals_h, name="Histórico",
            mode="lines+markers",
            line=dict(color=COLORES["historico"], width=1.5, dash="dot"),
            marker=dict(size=4, symbol="circle-open"),
            opacity=0.7,
        ))

    # Línea base
    fig.add_trace(go.Scatter(
        x=[p.anio for p in lb.anios],
        y=[getattr(p, campo) for p in lb.anios],
        name="Línea base",
        mode="lines+markers",
        line=dict(color=COLORES["base"], dash="dot", width=2),
        marker=dict(size=5),
    ))

    # Escenarios
    for i, (nombre, pm) in enumerate(escenarios):
        color = PALETA_ESC[i % len(PALETA_ESC)]
        fig.add_trace(go.Scatter(
            x=[p.anio for p in pm.anios],
            y=[getattr(p, campo) for p in pm.anios],
            name=nombre,
            mode="lines+markers",
            line=dict(color=color, width=2.5),
            marker=dict(size=6),
            fill="tonexty" if i == 0 else "none",
            fillcolor="rgba(37,99,235,0.06)" if i == 0 else None,
        ))

    if linea_meta is not None:
        fig.add_hline(
            y=linea_meta, line_dash="dash", line_color=COLORES["peligro"],
            annotation_text=f"Meta {linea_meta}{unidad}",
            annotation_position="top right",
        )

    fig.update_layout(
        title=dict(text=titulo, font=dict(size=13, color=COLORES["header"])),
        yaxis_title=unidad,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10)),
        plot_bgcolor=COLORES["fondo"], paper_bgcolor=COLORES["tarjeta"],
        margin=dict(l=40, r=20, t=52, b=30),
        hovermode="x unified",
    )
    return fig


def _tabla_df(lb: ProyeccionMultianual, sim: ProyeccionMultianual) -> pd.DataFrame:
    rows = []
    for a_s, a_b in zip(sim.anios, lb.anios, strict=True):
        rows.append({
            "Año":                   a_s.anio,
            "PIB real Δ% (esc)":     f"{a_s.pib_real_var:+.2f}%",
            "PIB real Δ% (base)":    f"{a_b.pib_real_var:+.2f}%",
            "Recaudación (esc) bn":  f"{a_s.recaudacion:.1f}",
            "Gasto (esc) bn":        f"{a_s.gasto:.1f}",
            "Balance % PIB (esc)":   f"{a_s.balance_efectivo_pib:+.2f}%",
            "Deuda % PIB (esc)":     f"{a_s.deuda_pib:.1f}%",
            "Inflación (esc)":       f"{a_s.inflacion:.1f}%",
        })
    return pd.DataFrame(rows)


def _csv_bytes(lb: ProyeccionMultianual, sim: ProyeccionMultianual) -> str:
    rows = []
    for a_s, a_b in zip(sim.anios, lb.anios, strict=True):
        rows.append({
            "anio": a_s.anio,
            "escenario": sim.nombre_escenario,
            "pib_real_var_esc": a_s.pib_real_var,
            "pib_real_var_base": a_b.pib_real_var,
            "pib_nominal_esc": a_s.pib_nominal,
            "recaudacion_esc": a_s.recaudacion,
            "recaudacion_base": a_b.recaudacion,
            "gasto_esc": a_s.gasto,
            "gasto_base": a_b.gasto,
            "balance_efectivo_pib_esc": a_s.balance_efectivo_pib,
            "balance_efectivo_pib_base": a_b.balance_efectivo_pib,
            "deuda_pib_esc": a_s.deuda_pib,
            "deuda_pib_base": a_b.deuda_pib,
            "inflacion_esc": a_s.inflacion,
            "inflacion_base": a_b.inflacion,
            "inversion_privada_var_esc": a_s.inversion_privada_var,
        })
    return pd.DataFrame(rows).to_csv(index=False)


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

app = Dash(
    __name__,
    title="Panel Macro-Fiscal Chile",
    suppress_callback_exceptions=True,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
server = app.server  # expone el Flask subyacente para gunicorn

# Store para escenarios guardados: lista de dicts serializables
_STORE_INIT: list = []


# ---------------------------------------------------------------------------
# Tooltips de los controles
# ---------------------------------------------------------------------------

_TOOLTIPS: dict[str, str] = {
    "iva": (
        "Impuesto al Valor Agregado. Tasa general aplicada al consumo de bienes y servicios. "
        "Chile mantiene 19% desde 1990. Representa ~45% de la recaudación tributaria total. "
        "Es regresivo: los hogares de menores ingresos destinan mayor proporción de su ingreso al consumo gravado."
    ),
    "idpc": (
        "Impuesto de Primera Categoría. Grava las rentas empresariales (capital). "
        "La carga se concentra fuertemente en el quintil más rico: Q5 soporta ~87% del total. "
        "Es el impuesto más progresivo del sistema tributario chileno."
    ),
    "brecha-iva": (
        "Porcentaje de la brecha de evasión/elusión del IVA que se logra cerrar mediante fiscalización. "
        "La brecha se estima en 4,4% del PIB (Jorratt 2024, SII). "
        "⚠ Efecto regresivo: fiscalizar el IVA sin compensación gasto social aumenta la carga sobre quintiles bajos."
    ),
    "brecha-idpc": (
        "Porcentaje de la brecha de evasión/elusión del IDPC que se cierra. "
        "Brecha estimada en 1,8% del PIB (Jorratt 2024). "
        "Efecto progresivo: el IDPC evadido está concentrado en empresas de mayor tamaño (Q5)."
    ),
    "consumo-gob": (
        "Cambio en el consumo corriente del gobierno (remuneraciones de funcionarios, bienes y servicios) "
        "expresado como puntos porcentuales del PIB. "
        "Multiplicador fiscal: 0,8x (Fornero, Lozano & Matus 2019, BCCh). "
        "Efecto sobre el PIB es inmediato pero menos persistente que la inversión pública."
    ),
    "inv-pub": (
        "Cambio en la Formación Bruta de Capital Fijo del sector público (infraestructura, obras) "
        "como pp del PIB. Multiplicador: 1,2x — el más alto del gasto público "
        "(Fornero et al. 2019). Genera efectos positivos sobre la productividad privada en el largo plazo."
    ),
    "transferencias": (
        "Cambio en transferencias monetarias directas a hogares (pensiones, subsidios, bonos de emergencia) "
        "como pp del PIB. Multiplicador: 0,6x. "
        "Instrumento más progresivo: el 31% del gasto se concentra en el quintil más pobre (Q1). "
        "Reduce el Gini más que cualquier otro instrumento de gasto."
    ),
    "tpm": (
        "Tasa de Política Monetaria del Banco Central de Chile. "
        "Una TPM alta encarece el crédito y reduce la inversión privada. "
        "En este modelo afecta la inversión privada (FBKF) y el nivel de actividad, "
        "pero NO impacta directamente el balance fiscal del gobierno."
    ),
    "ptf": (
        "Cambio en la Productividad Total de los Factores, que captura shocks de tecnología, "
        "clima de negocios, reformas estructurales o fenómenos climáticos. "
        "+1pp PTF equivale a ~0,8pp adicional de crecimiento del PIB anual. "
        "Exógeno al modelo fiscal — no genera recaudación adicional."
    ),
    "anios": (
        "Horizonte de proyección en años, desde 2026. "
        "Define la extensión de la tabla y los gráficos de resultados. "
        "Proyecciones a más de 6 años tienen mayor incertidumbre dado el modelo semi-estructural."
    ),
}

# KPI outputs
_TOOLTIPS_KPI: dict[str, str] = {
    "pib": (
        "Variación acumulada del PIB real respecto a la línea base en todo el horizonte de proyección. "
        "Un valor positivo indica que el escenario genera más crecimiento que la trayectoria tendencial."
    ),
    "deuda": (
        "Deuda bruta del gobierno central como % del PIB al final del horizonte. "
        "Meta prudente de DIPRES: 45% del PIB. Superar este umbral activa la alerta roja."
    ),
    "balance": (
        "Balance fiscal efectivo (ingresos − gastos) como % del PIB. "
        "El balance estructural ajusta por el ciclo económico y el precio del cobre. "
        "La regla de balance estructural de Chile apunta a −1% del PIB."
    ),
    "recaudacion": (
        "Variación acumulada de la recaudación tributaria total (IVA + IDPC + otros) "
        "respecto a la línea base, expresada en billones de CLP."
    ),
}


def _label_info(texto: str, tip_key: str) -> html.Div:
    """Etiqueta de slider con ícono ⓘ que muestra un tooltip CSS al hover."""
    return html.Div(
        style={"display": "flex", "alignItems": "center", "gap": "5px", "marginBottom": "4px"},
        children=[
            html.Span(texto, style={"fontSize": "0.82rem", "color": "#374151", "fontWeight": "600"}),
            html.Span("ⓘ", className="tip-icon", **{"data-tip": _TOOLTIPS[tip_key]}),
        ],
    )


# ---------------------------------------------------------------------------
# Panel de controles — definido ANTES del layout para poder usarse en él
# ---------------------------------------------------------------------------

def _panel_controles() -> html.Div:
    return html.Div(style={"width": "290px", "flexShrink": "0"}, children=[

        # Tributaria
        html.Div(style=CARD_STYLE, children=[
            html.H3("🏛 Política Tributaria",
                    style={"margin": "0 0 12px", "fontSize": "0.92rem", "color": COLORES["header"]}),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("IVA (%)", "iva"),
                dcc.Slider(id="sl-iva", min=15, max=25, step=0.5, value=19,
                           marks={i: str(i) for i in range(15, 26, 2)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("IDPC — Imp. Primera Categoría (%)", "idpc"),
                dcc.Slider(id="sl-idpc", min=18, max=35, step=0.5, value=27,
                           marks={i: str(i) for i in range(18, 36, 3)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("Cierre brecha IVA (%)", "brecha-iva"),
                dcc.Slider(id="sl-brecha-iva", min=0, max=100, step=5, value=0,
                           marks={0: "0", 50: "50", 100: "100"},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("Cierre brecha IDPC (%)", "brecha-idpc"),
                dcc.Slider(id="sl-brecha-idpc", min=0, max=100, step=5, value=0,
                           marks={0: "0", 50: "50", 100: "100"},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
        ]),

        # Gasto
        html.Div(style=CARD_STYLE, children=[
            html.H3("💰 Política de Gasto",
                    style={"margin": "0 0 12px", "fontSize": "0.92rem", "color": COLORES["header"]}),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("Δ Consumo gobierno (pp PIB)", "consumo-gob"),
                dcc.Slider(id="sl-consumo-gob", min=-3, max=3, step=0.25, value=0,
                           marks={i: str(i) for i in range(-3, 4)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("Δ Inversión pública (pp PIB)", "inv-pub"),
                dcc.Slider(id="sl-inv-pub", min=-3, max=3, step=0.25, value=0,
                           marks={i: str(i) for i in range(-3, 4)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("Δ Transferencias (pp PIB)", "transferencias"),
                dcc.Slider(id="sl-transferencias", min=-3, max=3, step=0.25, value=0,
                           marks={i: str(i) for i in range(-3, 4)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
        ]),

        # Monetaria & Estructural
        html.Div(style=CARD_STYLE, children=[
            html.H3("🏦 Monetaria & Estructural",
                    style={"margin": "0 0 12px", "fontSize": "0.92rem", "color": COLORES["header"]}),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("TPM (%)", "tpm"),
                dcc.Slider(id="sl-tpm", min=0.5, max=12, step=0.25, value=4.5,
                           marks={i: str(i) for i in [1, 3, 4.5, 6, 9, 12]},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("Δ PTF anual (pp)", "ptf"),
                dcc.Slider(id="sl-ptf", min=-1, max=1, step=0.05, value=0,
                           marks={-1: "-1", -0.5: "-0.5", 0: "0", 0.5: "0.5", 1: "1"},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                _label_info("Horizonte de proyección (años)", "anios"),
                dcc.Slider(id="sl-anios", min=3, max=10, step=1, value=6,
                           marks={i: str(i) for i in range(3, 11)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
        ]),

        # Toggle datos históricos
        html.Div(id="contenedor-toggle-hist", style={"marginBottom": "10px"}),

        # Botones
        html.Div(style={"display": "flex", "flexDirection": "column", "gap": "8px"}, children=[
            html.Button("↺ Restablecer línea base", id="btn-reset", n_clicks=0,
                        style={"padding": "10px", "backgroundColor": COLORES["header"],
                               "color": "white", "border": "none", "borderRadius": "8px",
                               "cursor": "pointer", "fontSize": "0.85rem", "fontWeight": "600"}),
            html.Button("＋ Guardar escenario", id="btn-guardar", n_clicks=0,
                        style={"padding": "10px", "backgroundColor": COLORES["esc1"],
                               "color": "white", "border": "none", "borderRadius": "8px",
                               "cursor": "pointer", "fontSize": "0.85rem", "fontWeight": "600"}),
            html.Button("⬇ Exportar CSV", id="btn-csv", n_clicks=0,
                        style={"padding": "10px", "backgroundColor": "#059669",
                               "color": "white", "border": "none", "borderRadius": "8px",
                               "cursor": "pointer", "fontSize": "0.85rem", "fontWeight": "600"}),
            html.Button("📄 Exportar Reporte Técnico", id="btn-reporte", n_clicks=0,
                        style={"padding": "10px", "backgroundColor": "#7C3AED",
                               "color": "white", "border": "none", "borderRadius": "8px",
                               "cursor": "pointer", "fontSize": "0.85rem", "fontWeight": "600"}),
        ]),

        html.Div(id="msg-guardado", style={"marginTop": "8px", "fontSize": "0.78rem", "color": COLORES["ok"]}),
    ])


def _contenido_blog() -> html.Div:
    """Tab estático con documentación del modelo extraída del PDF técnico."""

    S = {"backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
         "padding": "24px 32px", "marginBottom": "20px",
         "border": f"1px solid {COLORES['borde']}", "boxShadow": "0 1px 3px rgba(0,0,0,.06)"}
    H2 = {"margin": "0 0 14px", "fontSize": "1.05rem", "color": COLORES["header"],
          "fontWeight": "700", "borderBottom": f"2px solid {COLORES['borde']}", "paddingBottom": "8px"}
    H3 = {"margin": "16px 0 6px", "fontSize": "0.92rem", "color": COLORES["header"], "fontWeight": "600"}
    P  = {"fontSize": "0.88rem", "color": "#374151", "lineHeight": "1.65", "margin": "0 0 10px"}
    LI = {"fontSize": "0.88rem", "color": "#374151", "lineHeight": "1.65", "marginBottom": "5px"}
    BADGE = {"display": "inline-block", "padding": "2px 9px", "borderRadius": "9999px",
             "fontSize": "0.72rem", "fontWeight": "600", "marginRight": "4px"}

    def badge(texto: str, color: str = "#DBEAFE", text_color: str = "#1E40AF") -> html.Span:
        return html.Span(texto, style={**BADGE, "backgroundColor": color, "color": text_color})

    def tabla_simple(cabeceras: list, filas: list) -> html.Table:
        return html.Table(style={"width": "100%", "borderCollapse": "collapse",
                                 "fontSize": "0.82rem", "marginTop": "10px"}, children=[
            html.Thead(html.Tr([
                html.Th(c, style={"backgroundColor": COLORES["header"], "color": "white",
                                  "padding": "8px 12px", "textAlign": "left", "fontWeight": "600"})
                for c in cabeceras
            ])),
            html.Tbody([
                html.Tr([
                    html.Td(cel, style={"padding": "7px 12px",
                                        "borderBottom": f"1px solid {COLORES['borde']}",
                                        "backgroundColor": "#F9FAFB" if i % 2 else "white"})
                    for cel in fila
                ]) for i, fila in enumerate(filas)
            ]),
        ])

    return html.Div(
        id="contenido-blog",
        style={"display": "none", "padding": "24px 32px", "maxWidth": "960px", "margin": "0 auto"},
        children=[

            # ── ENCABEZADO ────────────────────────────────────────────────────
            html.Div(style={**S, "background": "linear-gradient(135deg,#1E3A5F 0%,#2563EB 100%)",
                            "color": "white", "border": "none"}, children=[
                html.P("DOCUMENTACIÓN TÉCNICA", style={"fontSize": "0.72rem", "opacity": ".65",
                       "letterSpacing": "0.1em", "margin": "0 0 6px", "fontWeight": "600"}),
                html.H1("Modelo Macro-Fiscal Semi-Estructural — Chile",
                        style={"margin": "0 0 8px", "fontSize": "1.5rem", "color": "white", "fontWeight": "700"}),
                html.P("Versión 1.0 · Documento técnico de calibración",
                       style={"opacity": ".8", "fontSize": "0.88rem", "margin": "0 0 14px"}),
                html.Div(style={"display": "flex", "gap": "8px", "flexWrap": "wrap"}, children=[
                    badge("Python 3.11", "#1E40AF", "white"),
                    badge("Dash 4.3", "#065F46", "white"),
                    badge("Línea base: DIPRES IFP 4T25", "#92400E", "white"),
                    badge("Año base: 2026", "#374151", "white"),
                ]),
            ]),

            # ── 1. QUÉ ES ESTE PANEL ─────────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("1. ¿Qué es este panel?", style=H2),
                html.P(
                    "El Panel de Simulación de Políticas Públicas es una herramienta de análisis "
                    "macro-fiscal que traduce decisiones de política en efectos macroeconómicos y fiscales "
                    "modelables, con coeficientes referenciados a la literatura empírica chilena.",
                    style=P),
                html.P(
                    "Opera en frecuencia anual con horizonte de 5 a 10 años. Se calibra sobre el año base 2026 "
                    "y proyecta divergencias respecto a una línea base oficial (DIPRES, Informe de Finanzas Públicas). "
                    "Es un modelo semi-estructural: no es un DSGE completo, pero sí usa parámetros derivados "
                    "de modelos DSGE y SVAR estimados para Chile.",
                    style=P),
                html.P(
                    "La granularidad es suficiente para evaluar el impacto agregado de una decisión y su impacto "
                    "fiscal, pero no es microsimulación separada con microdatos Casen.",
                    style=P),
            ]),

            # ── 2. VARIABLES ────────────────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("2. Variables del modelo", style=H2),
                html.H3("Variables endógenas (output)", style=H3),
                tabla_simple(
                    ["Variable", "Símbolo", "Unidad"],
                    [
                        ["PIB real",                    "Y",       "Var. % anual"],
                        ["PIB nominal",                 "Y_n",     "Billones CLP"],
                        ["Recaudación tributaria",      "T",       "Billones CLP"],
                        ["Gasto público",               "G",       "Billones CLP"],
                        ["Balance fiscal efectivo",     "B = T–G", "% del PIB"],
                        ["Balance cíclicamente ajustado", "B*",    "% del PIB"],
                        ["Deuda bruta gobierno central","D",        "% del PIB"],
                        ["Inversión privada (FBKF)",   "I_p",     "Var. % anual"],
                        ["Inflación",                   "π",       "%"],
                        ["Brecha del producto",         "y_gap",   "%"],
                    ]
                ),
                html.H3("Variables exógenas (palancas de política)", style={**H3, "marginTop": "20px"}),
                tabla_simple(
                    ["Política", "Variable", "Rango razonable"],
                    [
                        ["Tasa IVA",                                  "τ_IVA",     "15–25%"],
                        ["Impuesto Primera Categoría",                "τ_IDPC",    "18–35%"],
                        ["Impuesto Global Complementario (máximo)",   "τ_IGC",     "30–50%"],
                        ["Royalty / Imp. específico minería",         "τ_ROY",     "0–15% (sobre operacional)"],
                        ["Gasto en consumo de gobierno",              "ΔG_c",      "Δ% PIB"],
                        ["Gasto en inversión pública",                "ΔG_i",      "Δ% PIB"],
                        ["Transferencias monetarias",                 "ΔTR",       "Δ% PIB"],
                        ["Tasa de Política Monetaria",                "TPM",       "0,5–12%"],
                        ["Reasignación entre ministerios",            "ΔG_min(j)", "Billones CLP"],
                    ]
                ),
            ]),

            # ── 3. PARÁMETROS BASE 2026 ──────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("3. Parámetros base 2026 (línea base oficial)", style=H2),
                html.P("Fuente: DIPRES, Informe de Finanzas Públicas 4T 2025 (febrero 2026) y Ley 21.796.", style=P),
                tabla_simple(
                    ["Parámetro", "Valor", "Fuente"],
                    [
                        ["PIB nominal 2026 estimado",         "353,3 bn CLP",           "IFP 4T25, DIPRES"],
                        ["PIB tendencial 2026–2030 promedio", "2,1% no minero / 2,2% total", "Comité Consultivo + BCCh"],
                        ["Crecimiento PTF tendencial",        "0,35% anual",             "Comité Consultivo 2025"],
                        ["Gasto público total",               "$88,5 bn (25,8% PIB)",    "IFP 4T25"],
                        ["Ingresos efectivos 2026",           "$79,2 bn (22,0% PIB)",    "IFP 4T25"],
                        ["Ingresos estructurales 2026",       "$76,2 bn (21,6% PIB)",    "IFP 4T25"],
                        ["Déficit efectivo proyectado",       "1,8% PIB",                "IFP 4T25"],
                        ["Déficit cíclicamente ajustado",     "2,7% PIB",                "IFP 4T25"],
                        ["Deuda bruta gobierno central",      "43,2% PIB ($152,6 bn)",   "IFP 4T25"],
                        ["Meta deuda prudente",               "45% PIB",                 "Decreto 542/2025 Hacienda"],
                        ["Tasa de Política Monetaria",        "4,5%",                    "BCCh, dic 2025"],
                        ["Precio referencia cobre",           "US¢438/lb",               "Comité Cobre, julio 2025"],
                        ["Tasa IVA",                          "19%",                     "DL 825"],
                        ["Tasa IDPC (régimen general)",       "27%",                     "Ley sobre Impuesto a la Renta"],
                        ["Tasa IDPC (Pyme régimen 14D)",      "12,5% (2025, transitoria)","SII"],
                        ["IVA participación en recaudación",  "~50% (vs 40% OCDE)",      "DIPRES"],
                        ["Renta participación en recaudación","~60%",                    "DIPRES"],
                    ]
                ),
                html.H3("Brecha de cumplimiento tributario (Jorratt para SII, 2024)", style={**H3, "marginTop": "20px"}),
                tabla_simple(
                    ["Impuesto", "Brecha (% PIB)", "Tasa de incumplimiento"],
                    [
                        ["IVA",               "1,8%", "18,4%"],
                        ["Primera Categoría", "4,7%", "51,4%"],
                        ["Total",             "6,5%", "—"],
                    ]
                ),
                html.P(
                    "Este es el universo de recaudación adicional teóricamente capturable por fiscalización, sin tocar tasas.",
                    style={**P, "marginTop": "10px", "fontStyle": "italic", "color": "#6B7280"}),
            ]),

            # ── 4. SISTEMA DE ECUACIONES ─────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("4. Sistema de ecuaciones del modelo", style=H2),

                html.H3("4.1 PIB tendencial (Cobb-Douglas)", style=H3),
                html.Div("ΔY_tend = ΔPTF + α · ΔL + (1 − α) · ΔK",
                         style={"backgroundColor": "#F0F4FF", "borderLeft": "4px solid #2563EB",
                                "padding": "10px 16px", "borderRadius": "0 8px 8px 0",
                                "fontFamily": "monospace", "fontSize": "0.9rem", "color": "#1E40AF",
                                "margin": "6px 0 10px"}),
                html.P("donde α = 0,5 (BCCh). Esto se usa para descomponer en línea base; "
                       "las simulaciones de política perturban este vector.", style=P),

                html.H3("4.2 PIB efectivo (con efecto cíclico)", style=H3),
                html.Div("ΔY_t = ΔY_tend + multiplicadores · shocks_políticos + ε",
                         style={"backgroundColor": "#F0F4FF", "borderLeft": "4px solid #2563EB",
                                "padding": "10px 16px", "borderRadius": "0 8px 8px 0",
                                "fontFamily": "monospace", "fontSize": "0.9rem", "color": "#1E40AF",
                                "margin": "6px 0 10px"}),

                html.H3("Multiplicadores fiscales (Fornero, Guerra-Salas & Pérez, 2019 · BCCh)", style=H3),
                tabla_simple(
                    ["Componente del gasto", "Multiplicador estimado", "Aplicación"],
                    [
                        ["Gasto total agregado", "= 1,0", "Default si no se desagrega"],
                        ["Consumo de gobierno",  "= 0,8", "Δ en compras y remuneraciones del Estado"],
                        ["Inversión pública",    "= 2,0", "Δ en FBKF gobierno (infraestructura, MOP)"],
                        ["Transferencias",       "< 1,0 (≈0,7)", "Δ en transferencias monetarias a hogares"],
                    ]
                ),
                html.P("Implementación: si la política agrega 1% del PIB en inversión pública, "
                       "ΔY = +2,0% (efecto pico, decae a 0 en ~3 años).", style={**P, "marginTop": "10px"}),

                html.H3("4.3 Recaudación tributaria", style=H3),
                html.P("La elasticidad clave es la elasticidad recaudación-PIB. "
                       "Hay dos estimaciones de referencia para Chile:", style=P),
                tabla_simple(
                    ["Categoría", "Elasticidad (Rodríguez/Escobar/Jorratt 2009, DIPRES)", "Elasticidad (Cerda et al. 2019)"],
                    [
                        ["Impuestos directos (Renta)", "1,63", "1,83–1,90"],
                        ["Impuestos indirectos (IVA)", "1,04", "1,24–1,40"],
                    ]
                ),
                html.P("Recomendación: usar Rodríguez et al. para línea base "
                       "(es la que usa DIPRES en sus proyecciones oficiales) y Cerda et al. "
                       "como escenario alternativo.", style={**P, "marginTop": "10px"}),

                html.H3("Cambio de tasa (en base):", style=H3),
                html.Ul(style={"paddingLeft": "20px", "margin": "4px 0 12px"}, children=[
                    html.Li("ΔT_IVA = (Δτ_IVA + Δcumplimiento_IVA) × base_consumo", style=LI),
                    html.Li("ΔT_IDPC = Δτ_IDPC · base_imponible − ajuste_inversión", style=LI),
                ]),

                html.H3("4.4 Inversión privada (sensibilidad al IDPC)", style=H3),
                html.Div("Δ%I_p = ε_I · Δτ_IDPC",
                         style={"backgroundColor": "#F0F4FF", "borderLeft": "4px solid #2563EB",
                                "padding": "10px 16px", "borderRadius": "0 8px 8px 0",
                                "fontFamily": "monospace", "fontSize": "0.9rem", "color": "#1E40AF",
                                "margin": "6px 0 10px"}),
                html.P("con elasticidad ε_I = −0,5 (SOFOFA, basada en Comisión Marfán 2023). "
                       "Esto significa que una rebaja de 4pp del IDPC genera un aumento de +14,8% "
                       "en FBKF (sobre base US$91.000 millones, +US$66.700 millones en 4 años). "
                       "Efecto en PIB de largo plazo: cada −1pp IDPC → +0,65% PIB en nivel "
                       "distribuido a 10 años. Cuidado con curva de Laffer.", style=P),

                html.H3("4.5 Servicio de la deuda", style=H3),
                html.Div("D_t = D_{t−1} + (G_t − T_t) − seigniorage + Δtipo_de_cambio · D_externa",
                         style={"backgroundColor": "#F0F4FF", "borderLeft": "4px solid #2563EB",
                                "padding": "10px 16px", "borderRadius": "0 8px 8px 0",
                                "fontFamily": "monospace", "fontSize": "0.9rem", "color": "#1E40AF",
                                "margin": "6px 0 10px"}),
                html.P("Regla de pulgar: cada +100pb TPM → +0,4% PIB en intereses acumulados a 5 años.", style=P),

                html.H3("4.6 Acumulación de deuda", style=H3),
                html.Div("π_t = α · e · c + ε_gap · y_gap + ψ · π_importada + r",
                         style={"backgroundColor": "#F0F4FF", "borderLeft": "4px solid #2563EB",
                                "padding": "10px 16px", "borderRadius": "0 8px 8px 0",
                                "fontFamily": "monospace", "fontSize": "0.9rem", "color": "#1E40AF",
                                "margin": "6px 0 10px"}),
                html.P("donde φ = 0,15 (sensibilidad inflación a brecha producto, Chile post-2010); "
                       "π_importada ligada a tipo de cambio y precio internacional de commodities.", style=P),

                html.H3("4.7 Brecha del producto", style=H3),
                html.P("Cierra naturalmente en ~2 años si no hay nuevos shocks. La regla de Taylor del BCCh "
                       "implícita reacciona a y_gap y a (π − meta).", style=P),
            ]),

            # ── 5. SUBMÓDULOS ────────────────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("5. Submódulos por tipo de política", style=H2),

                html.H3("5.1 Política tributaria", style=H3),
                html.P("Inputs: τ_IVA, τ_IDPC, τ_IGC, τ_ROY, fiscalización (cierre de brecha). Mecanismo:", style=P),
                html.Ol(style={"paddingLeft": "20px"}, children=[
                    html.Li("Calcular Δrecaudación estática (solo cambio de tasa, base constante)", style=LI),
                    html.Li("Aplicar elasticidades de comportamiento (consumo cae si sube IVA, inversión cae si sube IDPC)", style=LI),
                    html.Li("Recalcular base imponible ajustada", style=LI),
                    html.Li("Computar recaudación dinámica", style=LI),
                    html.Li("Si cambio > ±3% PIB, aplicar loop retroalimentación (efecto de segundo orden)", style=LI),
                ]),
                html.P("Limitación honesta: no modelamos efectos de equilibrio general completo. "
                       "Las elasticidades son parciales.", style={**P, "fontStyle": "italic", "color": "#6B7280"}),

                html.H3("5.2 Reasignación de gasto", style=H3),
                html.P("Inputs: ΔG_min(j) para cada ministerio j, sujeto a ΣΔG_min(j) = 0 (suma cero) "
                       "o relajando con financiamiento.", style=P),
                html.Ol(style={"paddingLeft": "20px"}, children=[
                    html.Li("Aplicar multiplicador correspondiente según el tipo de gasto (consumo, inversión, transferencias)", style=LI),
                    html.Li("Los distintos ministerios tienen mezclas distintas. Ejemplo (calibrar caso por caso): MOP 80% inversión / 20% consumo → multiplicador ponderado ≈ 1,8", style=LI),
                    html.Li("Sumar impactos sectoriales y agregar", style=LI),
                ]),
                html.P("Importante: este módulo es solo para el corto-medio plazo. Los efectos de largo plazo "
                       "de educación o salud sobre productividad (PTF) son canales separados que requieren "
                       "modelación independiente (efecto sobre años de escolaridad, esperanza de vida, etc.).", style=P),

                html.H3("5.3 Política monetaria (TPM)", style=H3),
                html.P("Inputs: TPM (herramienta), expectativa de inflación, regla de Taylor.", style=P),
                html.Ol(style={"paddingLeft": "20px"}, children=[
                    html.Li("ΔTPM → Δtasas de mercado (pass-through ~0,7 a 1 año, ~1,0 a 2 años)", style=LI),
                    html.Li("Δtasas → Δconsumo (elasticidad −0,1) y Δinversión (elasticidad −0,5)", style=LI),
                    html.Li("Δdemanda agregada → Δbrecha producto → Δinflación (vía Phillips)", style=LI),
                    html.Li("ΔTPM → Δcosto deuda interna (directo)", style=LI),
                    html.Li("ΔTPM (frente a tasas externas) → Δtipo de cambio → Δinflación importada → Δdeuda externa en CLP", style=LI),
                ]),
                html.P("Nota: en Chile el BCCh es autónomo. En el panel esto es contrafactual "
                       "(\"¿qué pasaría si la TPM fuera X%?\"), no palanca directa del Ejecutivo.", style={**P, "fontStyle": "italic", "color": "#6B7280"}),

                html.H3("5.4 Reformas estructurales", style=H3),
                html.P("Las reformas (pensiones, salud, regulatorias) afectan el PIB tendencial, no el cíclico. "
                       "El canal típico es vía participación laboral L o PTF.", style=P),
                html.Ul(style={"paddingLeft": "20px", "margin": "4px 0 10px"}, children=[
                    html.Li("Reforma de Pensiones (Ley 21.735, 2025): aumenta cotización en 6pp gradualmente; "
                            "Costo fiscal 1,2% PIB; efecto PTF: +0,2 a +0,4pp/año en 5 años (vía ahorro forzoso + mercado de capitales)", style=LI),
                    html.Li("Ley Marco de Permisos Sectoriales (Ley 21.770): reduce burocracia regulatoria a inversión; "
                            "Efecto estimado en PIB tendencial +0,2 a +0,5pp/año (Comisión Fiscal y Crecimiento Tendencial 2023); "
                            "efecto estimado en PIB: +0,2 a +0,5pp/año en 5 años", style=LI),
                ]),
            ]),

            # ── 6. FUENTES DE DATOS ──────────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("6. Fuentes de datos para alimentación automática", style=H2),
                tabla_simple(
                    ["Fuente", "Variables", "Acceso", "Frecuencia"],
                    [
                        ["DIPRES — Base presupuesto", "Gasto por partida/capítulo/programa/ítem", "XLS + PDF en dipres.gob.cl", "Anual + ejecución mensual"],
                        ["DIPRES — IFP (4 al año)",   "Ingresos, gastos, deuda, balance estructural", "PDF + datasets", "Trimestral"],
                        ["Banco Central — BDE",        "PIB, IPC, TPM, deuda externa, tipo de cambio", "API (si.bcentral.cl)", "Mensual/Trimestral"],
                        ["SII — Estadísticas tributarias", "Recaudación por impuesto, contribuyentes por tramo", "XLS en sii.cl", "Mensual + anual detallado"],
                        ["Cochilco",                   "Producción minera, precio cobre", "API", "Mensual"],
                        ["INE — Casen",                "Datos distributivos (deciles, pobreza)", "Microdatos", "Bianual"],
                        ["Consejo Fiscal Autónomo",    "Documentos de trabajo, elasticidades", "PDF en cfachile.cl", "Variable"],
                    ]
                ),
            ]),

            # ── 7. LIMITACIONES ──────────────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("7. Limitaciones honestas del modelo v1", style=H2),
                html.Ol(style={"paddingLeft": "20px"}, children=[
                    html.Li([html.B("No es DSGE completo: "), "no captura todos los efectos de equilibrio general ni expectativas racionales endógenas. Los resultados son indicativos."], style=LI),
                    html.Li([html.B("Coeficientes promediohistóricas: "), "las elasticidades no son estables. Cambios estructurales (ej. digitalización, demografía) modifican parámetros."], style=LI),
                    html.Li([html.B("No micro a nivel hogar: "), "el módulo de incidencia distributiva usa vectores de incidencia agregados calibrados con CASEN, no microdatos individuales."], style=LI),
                    html.Li([html.B("Sector externo simplificado: "), "el tipo de cambio entra como cuasi-exógeno influido por TPM y precio del cobre; no hay modelación explícita de cuenta corriente."], style=LI),
                    html.Li([html.B("Sin sector financiero detallado: "), "no hay modelación de transmisión bancaria, mercado de capitales, riesgo soberano explícitamente."], style=LI),
                    html.Li([html.B("Multiplicadores fiscales de Fornero et al. (2019): "), "estimados con datos pre-pandemia (2010–2019). Los efectos post-pandemia de largo plazo de salud y educación afectan PTF con rezagos de 10–20 años."], style=LI),
                    html.Li([html.B("Efectos de oferta de las reformas: "), "no modelados con detalle; capturados como shocks a PTF con rangos, pero el debate sobre magnitudes continúa."], style=LI),
                    html.Li([html.B("Curva de Laffer — Chile no está en el lado derecho: "), "la evidencia chilena e internacional sugiere que Chile no está en el lado derecho. La rebaja del IDPC no se autofinancia sin compensaciones en el otro lado."], style=LI),
                ]),
            ]),

            # ── 8. ROADMAP ────────────────────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("8. Roadmap de implementación", style=H2),
                tabla_simple(
                    ["Fase", "Objetivo", "Estado"],
                    [
                        ["0. Spec",           "Este documento",                                         "✓ Completado"],
                        ["1. Núcleo numérico","Implementar ecuaciones 3.1 a 3.8 en Python",             "✓ Completado"],
                        ["2. Calibración",    "Cargar parámetros oficiales, backtesting 2015–2024",     "✓ Completado"],
                        ["3. ETL",            "Pipeline de datos DIPRES + BCCh + SII",                  "✓ Completado"],
                        ["4. API",            "Servicio REST con endpoints /v1/simular, /v1/parametros","✓ Completado"],
                        ["5. Frontend",       "Dashboard con sliders y drill down",                     "✓ Completado"],
                        ["6. Validación",     "Módulo distributivo — incidencia por quintil (Casen)",   "✓ Completado"],
                        ["7. Reporte",        "Exportación HTML autocontenido con Plotly",              "✓ Completado"],
                        ["8. Producción",     "Docker + nginx · despliegue en servidor",                "✓ Completado"],
                    ]
                ),
            ]),

            # ── 9. REFERENCIAS ────────────────────────────────────────────────
            html.Div(style=S, children=[
                html.H2("9. Referencias bibliográficas", style=H2),
                html.H3("Multiplicadores fiscales en Chile:", style=H3),
                html.Ul(style={"paddingLeft": "20px", "margin": "4px 0 14px"}, children=[
                    html.Li("Fornero, J., Guerra-Salas, J. y Pérez, C. (2019). Multiplicadores Fiscales en Chile. Banco Central de Chile.", style=LI),
                ]),
                html.H3("Elasticidades tributarias:", style=H3),
                html.Ul(style={"paddingLeft": "20px", "margin": "4px 0 14px"}, children=[
                    html.Li("Rodríguez, J., Escobar, L. y Jorratt, M. (2009). Elasticidades tributarias en Chile. DIPRES.", style=LI),
                    html.Li("Cerda, R., Mies, V. y Salas, J. (2019). Estimación de elasticidades de los ingresos tributarios para Chile. CLAPES UC.", style=LI),
                    html.Li("Arend, M. et al. (2019). Estimación de elasticidades de los ingresos fiscales no tributarios para Chile. Consejo Fiscal Autónomo.", style=LI),
                ]),
                html.H3("PIB tendencial:", style=H3),
                html.Ul(style={"paddingLeft": "20px", "margin": "4px 0 14px"}, children=[
                    html.Li("Banco Central de Chile (2021). Recuadro V.1: PIB tendencial. IPoM Diciembre 2021.", style=LI),
                    html.Li("Comité Consultivo del PIB No Minero Tendencial (2025). Acta DIPRES.", style=LI),
                ]),
                html.H3("Impuesto corporativo e inversión:", style=H3),
                html.Ul(style={"paddingLeft": "20px", "margin": "4px 0 14px"}, children=[
                    html.Li("Comisión Marfán (2023). Informe sobre reforma tributaria y crecimiento. Ministerio de Hacienda.", style=LI),
                    html.Li("Cerda, R. y Valente, J. (2020). Impacto corporativo e inversión en Chile. CLAPES UC.", style=LI),
                    html.Li("Hacienda (2026). Informe de Estadísticas Tributarias.", style=LI),
                ]),
                html.H3("Brecha fiscal:", style=H3),
                html.Ul(style={"paddingLeft": "20px", "margin": "4px 0 14px"}, children=[
                    html.Li("Jorratt, M. (2024). Estimación de la evasión tributaria en Chile, IVA y Primera Categoría. SII.", style=LI),
                ]),
                html.H3("Marco fiscal:", style=H3),
                html.Ul(style={"paddingLeft": "20px", "margin": "4px 0 14px"}, children=[
                    html.Li("DIPRES. Informes de Finanzas Públicas (trimestrales).", style=LI),
                    html.Li("Decreto 542/2025 Hacienda — Política fiscal y ancla de deuda 45% PIB.", style=LI),
                    html.Li("Consejo Fiscal Autónomo. Documentos de trabajo (cfachile.cl).", style=LI),
                ]),
            ]),

            # ── FOOTER ────────────────────────────────────────────────────────
            html.Div(style={"textAlign": "center", "fontSize": "0.72rem", "color": "#9CA3AF",
                            "padding": "16px", "borderTop": f"1px solid {COLORES['borde']}"}, children=[
                "Panel de Simulación de Políticas Públicas — Chile · Modelo Macro-Fiscal Semi-Estructural v1.0 · ",
                html.Br(),
                "Fases 1–8 completadas · Línea base: DIPRES IFP 4T25 · Python 3.11 · Dash 4.3",
            ]),
        ],
    )


app.layout = html.Div(
    style={"fontFamily": "Inter, system-ui, sans-serif", "backgroundColor": COLORES["fondo"], "minHeight": "100vh"},
    children=[

        # Header
        html.Div(
            style={"backgroundColor": COLORES["header"], "color": "white",
                   "padding": "12px 28px", "display": "flex", "alignItems": "center", "gap": "16px"},
            children=[
                # Ícono bandera
                html.Span("🇨🇱", style={"fontSize": "1.6rem"}),
                # Título
                html.Div([
                    html.H1("Panel de Simulación de Políticas Públicas — Chile",
                            style={"margin": 0, "fontSize": "1.15rem", "fontWeight": "700"}),
                    html.P("Modelo macro-fiscal semi-estructural · Línea base: IFP 4T25 DIPRES",
                           style={"margin": 0, "fontSize": "0.72rem", "opacity": "0.70"}),
                ]),
                # Stats + Logo a la derecha
                html.Div(
                    style={"marginLeft": "auto", "display": "flex", "alignItems": "center", "gap": "20px"},
                    children=[
                        # Stats
                        html.Div(
                            style={"fontSize": "0.72rem", "opacity": "0.65", "textAlign": "right"},
                            children=[
                                f"PIB base 2026: ${P.PIB_NOMINAL_2026:,.1f} bn CLP",
                                html.Br(),
                                f"Deuda: {P.DEUDA_PIB_2026 * 100:.1f}% PIB · Ingresos: {P.INGRESOS_PIB_2026 * 100:.1f}% PIB",
                            ],
                        ),
                        # Separador
                        html.Div(style={"width": "1px", "height": "36px", "backgroundColor": "rgba(255,255,255,0.25)"}),
                        # Logo en contenedor blanco
                        html.Div(
                            style={"backgroundColor": "white", "borderRadius": "8px",
                                   "padding": "5px 10px", "display": "flex", "alignItems": "center"},
                            children=[
                                html.A(
                                    href="https://www.focusconsulting.cl",
                                    target="_blank",
                                    style={"display": "flex", "alignItems": "center"},
                                    children=[
                                        html.Img(
                                            src="/assets/logo-focus - copia.jpeg",
                                            style={"height": "34px", "objectFit": "contain", "cursor": "pointer"},
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),

        # Tabs
        dcc.Tabs(
            id="tabs",
            value="tab-sim",
            style={"margin": "0", "backgroundColor": COLORES["header"]},
            colors={"border": COLORES["header"], "primary": "#2563EB", "background": COLORES["header"]},
            children=[
                dcc.Tab(label="Simulador", value="tab-sim",
                        style={"color": "white", "backgroundColor": COLORES["header"], "border": "none", "padding": "10px 20px"},
                        selected_style={"color": "white", "backgroundColor": "#2563EB", "border": "none", "padding": "10px 20px", "fontWeight": "700"}),
                dcc.Tab(label="Comparador de escenarios", value="tab-comp",
                        style={"color": "white", "backgroundColor": COLORES["header"], "border": "none", "padding": "10px 20px"},
                        selected_style={"color": "white", "backgroundColor": "#2563EB", "border": "none", "padding": "10px 20px", "fontWeight": "700"}),
                dcc.Tab(label="Tabla de proyección", value="tab-tabla",
                        style={"color": "white", "backgroundColor": COLORES["header"], "border": "none", "padding": "10px 20px"},
                        selected_style={"color": "white", "backgroundColor": "#2563EB", "border": "none", "padding": "10px 20px", "fontWeight": "700"}),
                dcc.Tab(label="Impacto distributivo", value="tab-dist",
                        style={"color": "white", "backgroundColor": COLORES["header"], "border": "none", "padding": "10px 20px"},
                        selected_style={"color": "white", "backgroundColor": "#059669", "border": "none", "padding": "10px 20px", "fontWeight": "700"}),
                dcc.Tab(label="📖 Acerca del modelo", value="tab-blog",
                        style={"color": "white", "backgroundColor": COLORES["header"], "border": "none", "padding": "10px 20px"},
                        selected_style={"color": "white", "backgroundColor": "#92400E", "border": "none", "padding": "10px 20px", "fontWeight": "700"}),
            ],
        ),

        # Stores y descarga
        dcc.Store(id="store-escenarios", data=_STORE_INIT),
        dcc.Store(id="store-hist", data=True),
        dcc.Store(id="store-params", data=_DEFAULTS),
        dcc.Download(id="download-csv"),
        dcc.Download(id="download-reporte"),

        # ── TAB-SIM: controles + gráficos (siempre en DOM, oculto en otros tabs) ──
        html.Div(
            id="contenido-sim",
            style={"display": "flex", "gap": "18px", "padding": "18px 22px"},
            children=[
                _panel_controles(),
                html.Div(style={"flex": "1", "minWidth": "0"}, children=[
                    html.Div(id="kpis", style={
                        "display": "grid", "gridTemplateColumns": "repeat(4, 1fr)",
                        "gap": "12px", "marginBottom": "14px",
                    }),
                    html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"}, children=[
                        html.Div(style={"backgroundColor": COLORES["tarjeta"], "borderRadius": "10px", "padding": "6px", "border": f"1px solid {COLORES['borde']}"},
                                 children=[dcc.Graph(id="g-pib", config={"displayModeBar": False})]),
                        html.Div(style={"backgroundColor": COLORES["tarjeta"], "borderRadius": "10px", "padding": "6px", "border": f"1px solid {COLORES['borde']}"},
                                 children=[dcc.Graph(id="g-deuda", config={"displayModeBar": False})]),
                        html.Div(style={"backgroundColor": COLORES["tarjeta"], "borderRadius": "10px", "padding": "6px", "border": f"1px solid {COLORES['borde']}"},
                                 children=[dcc.Graph(id="g-balance", config={"displayModeBar": False})]),
                        html.Div(style={"backgroundColor": COLORES["tarjeta"], "borderRadius": "10px", "padding": "6px", "border": f"1px solid {COLORES['borde']}"},
                                 children=[dcc.Graph(id="g-recaudacion", config={"displayModeBar": False})]),
                    ]),
                    # Panel detalle al hacer clic en gráfico
                    html.Div(id="detalle-click", style={"display": "none", "marginTop": "12px"}),

                    html.P(
                        "⚠ Modelo semi-estructural. Resultados indicativos. "
                        "Multiplicadores: Fornero et al. (2019) BCCh · "
                        "Elasticidades: Rodríguez et al. (2009) DIPRES · "
                        "Brechas: Jorratt (2024) SII · Inversión–IDPC: Comisión Marfán (2023).",
                        style={"fontSize": "0.70rem", "color": "#6B7280", "marginTop": "10px",
                               "padding": "8px 12px", "backgroundColor": "#FEF3C7",
                               "borderRadius": "6px", "border": "1px solid #FCD34D"},
                    ),
                ]),
            ],
        ),

        # ── TAB-COMP: comparador (siempre en DOM, oculto en otros tabs) ──
        html.Div(
            id="contenido-comp",
            style={"display": "none", "padding": "18px 22px"},
            children=[
                html.Div(style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "marginBottom": "14px"}, children=[
                    html.H2("Comparador de escenarios guardados",
                            style={"margin": 0, "fontSize": "1.1rem", "color": COLORES["header"]}),
                    html.Button("🗑 Limpiar todos", id="btn-limpiar-esc", n_clicks=0,
                                style={"padding": "8px 16px", "backgroundColor": "#EF4444",
                                       "color": "white", "border": "none", "borderRadius": "6px",
                                       "cursor": "pointer", "fontSize": "0.82rem"}),
                ]),
                html.Div(id="comp-contenido"),
            ],
        ),

        # ── TAB-TABLA: tabla detallada (siempre en DOM, oculta en otros tabs) ──
        html.Div(
            id="contenido-tabla",
            style={"display": "none", "padding": "18px 22px"},
            children=[
                html.H2("Tabla de proyección detallada",
                        style={"margin": "0 0 12px", "fontSize": "1.1rem", "color": COLORES["header"]}),
                html.P("Los valores de escenario corresponden a la última simulación activa en el Simulador.",
                       style={"fontSize": "0.78rem", "color": "#6B7280", "marginBottom": "12px"}),
                html.Div(id="tabla-proyeccion"),
            ],
        ),

        # ── TAB-DIST: impacto distributivo (siempre en DOM, oculto en otros tabs) ──
        html.Div(
            id="contenido-dist",
            style={"display": "none", "padding": "18px 22px"},
            children=[
                html.H2("Impacto Distributivo por Quintil de Ingreso",
                        style={"margin": "0 0 4px", "fontSize": "1.1rem", "color": COLORES["header"]}),
                html.P("Incidencia de primer orden sobre ingreso disponible (CASEN 2022 · Jorratt 2024 · DIPRES 2023).",
                       style={"fontSize": "0.75rem", "color": "#6B7280", "marginBottom": "14px"}),
                # KPIs distributivos
                html.Div(id="dist-kpis", style={
                    "display": "grid", "gridTemplateColumns": "repeat(3, 1fr)",
                    "gap": "12px", "marginBottom": "16px",
                }),
                # Gráficos
                html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px", "marginBottom": "16px"}, children=[
                    html.Div(style={"backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
                                    "padding": "6px", "border": f"1px solid {COLORES['borde']}"},
                             children=[dcc.Graph(id="g-dist-ingreso", config={"displayModeBar": False})]),
                    html.Div(style={"backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
                                    "padding": "6px", "border": f"1px solid {COLORES['borde']}"},
                             children=[dcc.Graph(id="g-dist-contrib", config={"displayModeBar": False})]),
                ]),
                # Tabla detallada por quintil
                html.Div(id="dist-tabla"),
                html.P(
                    "⚠ Incidencia de primer orden (sin efectos de comportamiento). "
                    "Fuentes: CASEN 2022 (MDS) · Jorratt 2010/2024 (SII) · Comisión Marfán 2023 · DIPRES 2023.",
                    style={"fontSize": "0.70rem", "color": "#6B7280", "marginTop": "12px",
                           "padding": "8px 12px", "backgroundColor": "#FEF3C7",
                           "borderRadius": "6px", "border": "1px solid #FCD34D"},
                ),
            ],
        ),

        # ── TAB-BLOG: Acerca del modelo ──────────────────────────────────────
        _contenido_blog(),

        # ── FOOTER ───────────────────────────────────────────────────────────
        html.Footer(
            style={
                "backgroundColor": COLORES["header"],
                "color": "rgba(255,255,255,0.75)",
                "padding": "18px 28px",
                "display": "flex",
                "alignItems": "center",
                "justifyContent": "space-between",
                "gap": "16px",
                "flexWrap": "wrap",
                "marginTop": "auto",
            },
            children=[
                html.Div(
                    style={"display": "flex", "alignItems": "center", "gap": "12px"},
                    children=[
                        html.A(
                            href="https://www.focusconsulting.cl",
                            target="_blank",
                            children=[
                                html.Img(
                                    src="/assets/logo-focus - copia.jpeg",
                                    style={"height": "28px", "objectFit": "contain",
                                           "filter": "brightness(0) invert(1)", "cursor": "pointer"},
                                ),
                            ],
                        ),
                        html.Span(
                            "Desarrollado por Manuel Villegas · Focus Consulting",
                            style={"fontSize": "0.78rem", "fontWeight": "600"},
                        ),
                    ],
                ),
                html.A(
                    "www.focusconsulting.cl",
                    href="https://www.focusconsulting.cl",
                    target="_blank",
                    style={
                        "color": "rgba(255,255,255,0.65)",
                        "fontSize": "0.78rem",
                        "textDecoration": "none",
                        "borderBottom": "1px solid rgba(255,255,255,0.3)",
                        "paddingBottom": "1px",
                    },
                ),
            ],
        ),
    ],
)

# ---------------------------------------------------------------------------
# Render de tabs
# ---------------------------------------------------------------------------

_SHOW = {"display": "flex", "gap": "18px", "padding": "18px 22px"}
_SHOW_BLOCK = {"display": "block", "padding": "18px 22px"}
_HIDE = {"display": "none"}


@callback(
    Output("contenido-sim",   "style"),
    Output("contenido-comp",  "style"),
    Output("contenido-tabla", "style"),
    Output("contenido-dist",  "style"),
    Output("contenido-blog",  "style"),
    Input("tabs", "value"),
)
def render_tab(tab: str) -> tuple:  # type: ignore[type-arg]
    sim   = _SHOW       if tab == "tab-sim"   else _HIDE
    comp  = _SHOW_BLOCK if tab == "tab-comp"  else _HIDE
    tabla = _SHOW_BLOCK if tab == "tab-tabla" else _HIDE
    dist  = _SHOW_BLOCK if tab == "tab-dist"  else _HIDE
    blog  = _SHOW_BLOCK if tab == "tab-blog"  else _HIDE
    return sim, comp, tabla, dist, blog


# ---------------------------------------------------------------------------
# Callback reset
# ---------------------------------------------------------------------------

@callback(
    Output("sl-iva", "value"),
    Output("sl-idpc", "value"),
    Output("sl-brecha-iva", "value"),
    Output("sl-brecha-idpc", "value"),
    Output("sl-consumo-gob", "value"),
    Output("sl-inv-pub", "value"),
    Output("sl-transferencias", "value"),
    Output("sl-tpm", "value"),
    Output("sl-ptf", "value"),
    Output("sl-anios", "value"),
    Input("btn-reset", "n_clicks"),
    prevent_initial_call=True,
)
def resetear(_n: int) -> tuple:  # type: ignore[type-arg]
    d = _DEFAULTS
    return (d["iva"], d["idpc"], d["brecha_iva"], d["brecha_idpc"],
            d["consumo_gob"], d["inv_pub"], d["transferencias"],
            d["tpm"], d["ptf"], d["anios"])


# ---------------------------------------------------------------------------
# Callback principal — simulador
# ---------------------------------------------------------------------------

@callback(
    Output("kpis", "children"),
    Output("g-pib", "figure"),
    Output("g-deuda", "figure"),
    Output("g-balance", "figure"),
    Output("g-recaudacion", "figure"),
    Output("store-params", "data"),
    Input("sl-iva", "value"),
    Input("sl-idpc", "value"),
    Input("sl-brecha-iva", "value"),
    Input("sl-brecha-idpc", "value"),
    Input("sl-consumo-gob", "value"),
    Input("sl-inv-pub", "value"),
    Input("sl-transferencias", "value"),
    Input("sl-tpm", "value"),
    Input("sl-ptf", "value"),
    Input("sl-anios", "value"),
    Input("store-hist", "data"),
)
def actualizar(
    iva: float, idpc: float, brecha_iva: float, brecha_idpc: float,
    consumo_gob: float, inv_pub: float, transferencias: float,
    tpm: float, ptf: float, anios: int, mostrar_hist: bool,
) -> tuple:  # type: ignore[type-arg]
    esc = _escenario_desde_sliders(
        iva, idpc, brecha_iva, brecha_idpc,
        consumo_gob, inv_pub, transferencias,
        tpm, ptf, nombre="Escenario activo",
    )
    lb  = linea_base(anios=anios)
    sim = simular(esc, anios=anios)

    ult_lb  = lb.anios[-1]
    ult_sim = sim.anios[-1]
    pib_acum_delta = sum(p.pib_real_var for p in sim.anios) - sum(p.pib_real_var for p in lb.anios)
    rec_acum_delta = sum(p.recaudacion  for p in sim.anios) - sum(p.recaudacion  for p in lb.anios)

    kpis = [
        _tarjeta_kpi("ΔPIB acumulado vs base",   f"{pib_acum_delta:+.1f}pp",
                     f"Suma diferencias {anios} años", tip_key="pib"),
        _tarjeta_kpi("Deuda/PIB año final",      f"{ult_sim.deuda_pib:.1f}%",
                     f"Meta: 45% · base: {ult_lb.deuda_pib:.1f}%",
                     alerta=ult_sim.deuda_pib > 45, tip_key="deuda"),
        _tarjeta_kpi("Balance fiscal año final", f"{ult_sim.balance_efectivo_pib:.1f}%",
                     f"Base: {ult_lb.balance_efectivo_pib:.1f}% PIB",
                     alerta=ult_sim.balance_efectivo_pib < -3, tip_key="balance"),
        _tarjeta_kpi("ΔRecaudación acumulada",   f"{rec_acum_delta:+.1f} bn",
                     f"Billones CLP · {anios} años", tip_key="recaudacion"),
    ]

    escenarios = [("Escenario activo", sim)]
    g_pib      = _fig_lineas(lb, escenarios, "pib_real_var",        "Crecimiento PIB real (% anual)",  "%",      campo_hist="pib_real_var",        mostrar_hist=mostrar_hist)
    g_deuda    = _fig_lineas(lb, escenarios, "deuda_pib",            "Deuda bruta / PIB (%)",           "%",      linea_meta=45.0, campo_hist="deuda_pib",           mostrar_hist=mostrar_hist)
    g_balance  = _fig_lineas(lb, escenarios, "balance_efectivo_pib", "Balance fiscal efectivo (% PIB)", "% PIB",  linea_meta=0.0,  campo_hist="balance_efectivo_pib", mostrar_hist=mostrar_hist)
    g_rec      = _fig_lineas(lb, escenarios, "recaudacion",          "Recaudación tributaria (bn CLP)", "bn CLP", campo_hist="recaudacion",         mostrar_hist=mostrar_hist)

    params = dict(iva=iva, idpc=idpc, brecha_iva=brecha_iva, brecha_idpc=brecha_idpc,
                  consumo_gob=consumo_gob, inv_pub=inv_pub, transferencias=transferencias,
                  tpm=tpm, ptf=ptf, anios=anios)
    return kpis, g_pib, g_deuda, g_balance, g_rec, params


# ---------------------------------------------------------------------------
# Callback guardar escenario
# ---------------------------------------------------------------------------

@callback(
    Output("store-escenarios", "data"),
    Output("msg-guardado", "children"),
    Input("btn-guardar", "n_clicks"),
    State("store-escenarios", "data"),
    State("sl-iva", "value"),
    State("sl-idpc", "value"),
    State("sl-brecha-iva", "value"),
    State("sl-brecha-idpc", "value"),
    State("sl-consumo-gob", "value"),
    State("sl-inv-pub", "value"),
    State("sl-transferencias", "value"),
    State("sl-tpm", "value"),
    State("sl-ptf", "value"),
    State("sl-anios", "value"),
    prevent_initial_call=True,
)
def guardar_escenario(
    _n: int, guardados: list,
    iva: float, idpc: float, brecha_iva: float, brecha_idpc: float,
    consumo_gob: float, inv_pub: float, transferencias: float,
    tpm: float, ptf: float, anios: int,
) -> tuple:  # type: ignore[type-arg]
    if len(guardados) >= 3:
        return guardados, "⚠ Máximo 3 escenarios. Limpia desde el Comparador."
    idx = len(guardados) + 1
    nuevo = {
        "nombre": f"Escenario {idx}",
        "iva": iva, "idpc": idpc, "brecha_iva": brecha_iva, "brecha_idpc": brecha_idpc,
        "consumo_gob": consumo_gob, "inv_pub": inv_pub, "transferencias": transferencias,
        "tpm": tpm, "ptf": ptf, "anios": anios,
    }
    return guardados + [nuevo], f"✓ Escenario {idx} guardado."


# ---------------------------------------------------------------------------
# Callback limpiar escenarios
# ---------------------------------------------------------------------------

@callback(
    Output("store-escenarios", "data", allow_duplicate=True),
    Input("btn-limpiar-esc", "n_clicks"),
    prevent_initial_call=True,
)
def limpiar_escenarios(_n: int) -> list:
    return []


# ---------------------------------------------------------------------------
# Callback comparador
# ---------------------------------------------------------------------------

@callback(
    Output("comp-contenido", "children"),
    Input("store-escenarios", "data"),
)
def actualizar_comparador(guardados: list) -> html.Div:
    if not guardados:
        return html.Div(
            "No hay escenarios guardados. Ve al Simulador, ajusta los sliders y pulsa «Guardar escenario».",
            style={"color": "#6B7280", "padding": "30px", "textAlign": "center",
                   "backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
                   "border": f"1px solid {COLORES['borde']}"},
        )

    anios_max = max(e["anios"] for e in guardados)
    lb = linea_base(anios=anios_max)

    escenarios_pm: list[tuple[str, ProyeccionMultianual]] = []
    for e in guardados:
        esc = _escenario_desde_sliders(
            e["iva"], e["idpc"], e["brecha_iva"], e["brecha_idpc"],
            e["consumo_gob"], e["inv_pub"], e["transferencias"],
            e["tpm"], e["ptf"], nombre=e["nombre"],
        )
        pm = simular(esc, anios=e["anios"])
        escenarios_pm.append((e["nombre"], pm))

    # Tabla resumen comparativa
    filas_resumen = []
    for nombre, pm in escenarios_pm:
        ult = pm.anios[-1]
        dpib = sum(p.pib_real_var for p in pm.anios) - sum(p.pib_real_var for p in lb.anios[:len(pm.anios)])
        drec = sum(p.recaudacion  for p in pm.anios) - sum(p.recaudacion  for p in lb.anios[:len(pm.anios)])
        filas_resumen.append({
            "Escenario":               nombre,
            "ΔPIB acum. (pp)":         f"{dpib:+.2f}",
            "Deuda final (% PIB)":     f"{ult.deuda_pib:.1f}%",
            "Balance final (% PIB)":   f"{ult.balance_efectivo_pib:+.2f}%",
            "ΔRecaud. acum. (bn CLP)": f"{drec:+.1f}",
            "Inflación final (%)":     f"{ult.inflacion:.1f}%",
        })

    tabla_resumen = dash_table.DataTable(
        data=filas_resumen,
        columns=[{"name": c, "id": c} for c in filas_resumen[0]],
        style_table={"overflowX": "auto", "borderRadius": "8px"},
        style_header={"backgroundColor": COLORES["header"], "color": "white",
                      "fontWeight": "600", "fontSize": "0.78rem"},
        style_cell={"padding": "10px 14px", "fontSize": "0.82rem",
                    "fontFamily": "Inter, system-ui, sans-serif"},
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#F9FAFB"},
        ],
    )

    # Gráficos comparativos 2×2
    g_pib  = _fig_lineas(lb, escenarios_pm, "pib_real_var",        "PIB real Δ% anual", "%", campo_hist="pib_real_var")
    g_deu  = _fig_lineas(lb, escenarios_pm, "deuda_pib",            "Deuda/PIB (%)",    "%", linea_meta=45.0, campo_hist="deuda_pib")
    g_bal  = _fig_lineas(lb, escenarios_pm, "balance_efectivo_pib", "Balance % PIB",    "% PIB", linea_meta=0.0)
    g_rec  = _fig_lineas(lb, escenarios_pm, "recaudacion",          "Recaudación bn CLP", "bn CLP", campo_hist="recaudacion")

    graph_style = {"backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
                   "padding": "6px", "border": f"1px solid {COLORES['borde']}"}

    return html.Div([
        html.Div(style={"marginBottom": "16px"}, children=[tabla_resumen]),
        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"}, children=[
            html.Div(style=graph_style, children=[dcc.Graph(figure=g_pib,  config={"displayModeBar": False})]),
            html.Div(style=graph_style, children=[dcc.Graph(figure=g_deu,  config={"displayModeBar": False})]),
            html.Div(style=graph_style, children=[dcc.Graph(figure=g_bal,  config={"displayModeBar": False})]),
            html.Div(style=graph_style, children=[dcc.Graph(figure=g_rec,  config={"displayModeBar": False})]),
        ]),
    ])


# ---------------------------------------------------------------------------
# Callback tabla de proyección
# ---------------------------------------------------------------------------

@callback(
    Output("tabla-proyeccion", "children"),
    Input("store-params", "data"),
)
def actualizar_tabla(params: dict) -> html.Div:  # type: ignore[type-arg]
    p = params or _DEFAULTS
    esc = _escenario_desde_sliders(
        p["iva"], p["idpc"], p["brecha_iva"], p["brecha_idpc"],
        p["consumo_gob"], p["inv_pub"], p["transferencias"],
        p["tpm"], p["ptf"],
    )
    lb  = linea_base(anios=p["anios"])
    sim = simular(esc, anios=p["anios"])
    df  = _tabla_df(lb, sim)

    return html.Div([
        dash_table.DataTable(
            data=df.to_dict("records"),
            columns=[{"name": c, "id": c} for c in df.columns],
            style_table={"overflowX": "auto"},
            style_header={"backgroundColor": COLORES["header"], "color": "white",
                          "fontWeight": "600", "fontSize": "0.80rem"},
            style_cell={"padding": "10px 14px", "fontSize": "0.82rem",
                        "fontFamily": "Inter, system-ui, sans-serif", "textAlign": "center"},
            style_data_conditional=[
                {"if": {"row_index": "odd"}, "backgroundColor": "#F9FAFB"},
            ],
        ),
    ])


# ---------------------------------------------------------------------------
# Callback exportar CSV
# ---------------------------------------------------------------------------

@callback(
    Output("download-csv", "data"),
    Input("btn-csv", "n_clicks"),
    State("store-params", "data"),
    prevent_initial_call=True,
)
def exportar_csv(_n: int, params: dict) -> dict:  # type: ignore[type-arg]
    if not _n:
        return no_update  # type: ignore[return-value]
    p = params or _DEFAULTS
    esc = _escenario_desde_sliders(
        p["iva"], p["idpc"], p["brecha_iva"], p["brecha_idpc"],
        p["consumo_gob"], p["inv_pub"], p["transferencias"],
        p["tpm"], p["ptf"], nombre="Escenario exportado",
    )
    lb  = linea_base(anios=p["anios"])
    sim = simular(esc, anios=p["anios"])
    contenido = _csv_bytes(lb, sim)
    return {"content": contenido, "filename": "proyeccion_macro_fiscal.csv", "type": "text/csv"}


# ---------------------------------------------------------------------------
# Callback toggle histórico — actualiza store y refresca aspecto del botón
# ---------------------------------------------------------------------------

@callback(
    Output("store-hist", "data"),
    Input("btn-toggle-hist", "n_clicks"),
    State("store-hist", "data"),
    prevent_initial_call=True,
)
def toggle_hist(_n: int, activo: bool) -> bool:
    return not activo


@callback(
    Output("contenedor-toggle-hist", "children"),
    Input("store-hist", "data"),
)
def render_toggle_hist(activo: bool) -> html.Button:
    label   = "📊 Histórico: ON"  if activo else "📊 Histórico: OFF"
    bg      = "#0D9488"           if activo else "#6B7280"
    return html.Button(
        label, id="btn-toggle-hist", n_clicks=0,
        style={
            "width": "100%", "padding": "9px",
            "backgroundColor": bg, "color": "white",
            "border": "none", "borderRadius": "8px",
            "cursor": "pointer", "fontSize": "0.85rem", "fontWeight": "600",
            "transition": "background-color 0.2s",
        },
    )


# ---------------------------------------------------------------------------
# Callback impacto distributivo
# ---------------------------------------------------------------------------

_QUINTIL_LABELS = ["Q1\n(20% más pobre)", "Q2", "Q3", "Q4", "Q5\n(20% más rico)"]
_QUINTIL_SHORT  = ["Q1", "Q2", "Q3", "Q4", "Q5"]
_CONTRIB_LABELS = {
    "iva":           "IVA",
    "idpc":          "IDPC",
    "transferencias": "Transferencias",
    "consumo_gob":   "Cons. Gobierno",
    "inversion":     "Inversión",
}
_CONTRIB_COLORS = ["#DC2626", "#7C3AED", "#059669", "#2563EB", "#D97706"]


@callback(
    Output("dist-kpis",      "children"),
    Output("g-dist-ingreso", "figure"),
    Output("g-dist-contrib", "figure"),
    Output("dist-tabla",     "children"),
    Input("store-params", "data"),
)
def actualizar_distributivo(params: dict) -> tuple:  # type: ignore[type-arg]
    from modelo.distributivo import parametros as D

    p   = params or _DEFAULTS
    esc = _escenario_desde_sliders(
        p["iva"], p["idpc"], p["brecha_iva"], p["brecha_idpc"],
        p["consumo_gob"], p["inv_pub"], p["transferencias"],
        p["tpm"], p["ptf"],
    )
    res = calcular_distributivo(esc)

    delta_pct = [q.delta_ingreso_disponible_pct for q in res.quintiles]
    delta_abs = [q.delta_ingreso_disponible_abs for q in res.quintiles]

    # ── KPIs ──────────────────────────────────────────────────────────────────
    gini_color = COLORES["ok"] if res.es_progresivo else COLORES["peligro"]
    gini_label = "Progresivo" if res.es_progresivo else "Regresivo"
    kpis = [
        _tarjeta_kpi("Gini base (CASEN 2022)",   f"{D.GINI_BASE:.3f}",   "Ingreso per cápita"),
        _tarjeta_kpi("Gini escenario",            f"{res.gini_escenario:.3f}",
                     f"ΔGini = {res.delta_gini:+.4f}",
                     alerta=not res.es_progresivo),
        _tarjeta_kpi("Efecto redistributivo",    gini_label,
                     f"Q{res.quintil_mas_beneficiado} más beneficiado · Q{res.quintil_mas_perjudicado} más perjudicado",
                     alerta=not res.es_progresivo),
    ]

    # ── Gráfico 1: cambio % ingreso disponible por quintil ───────────────────
    colores_barras = [COLORES["ok"] if v >= 0 else COLORES["peligro"] for v in delta_pct]
    fig_ingreso = go.Figure(go.Bar(
        x=_QUINTIL_SHORT,
        y=delta_pct,
        marker_color=colores_barras,
        text=[f"{v:+.2f}%" for v in delta_pct],
        textposition="outside",
    ))
    fig_ingreso.update_layout(
        title={"text": "Cambio en ingreso disponible (%)", "font": {"size": 13}},
        yaxis_title="% cambio",
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin={"t": 40, "b": 30, "l": 40, "r": 10},
        showlegend=False,
        height=300,
    )
    fig_ingreso.add_hline(y=0, line_dash="dot", line_color="#9CA3AF")

    # ── Gráfico 2: descomposición de contribuciones (barras apiladas) ────────
    _INGRESO_ANUAL_Q_LIST = list(D.INGRESO_BASE_Q * 12 * D.N_HOGARES_Q / 1e9)
    campos = ["contribucion_iva", "contribucion_idpc", "contribucion_transferencias",
              "contribucion_consumo_gob", "contribucion_inversion"]
    fig_contrib = go.Figure()
    for i, campo in enumerate(campos):
        vals = [getattr(q, campo) / _INGRESO_ANUAL_Q_LIST[qi] * 100
                for qi, q in enumerate(res.quintiles)]
        nombre = list(_CONTRIB_LABELS.values())[i]
        fig_contrib.add_trace(go.Bar(
            name=nombre,
            x=_QUINTIL_SHORT,
            y=vals,
            marker_color=_CONTRIB_COLORS[i],
        ))
    fig_contrib.update_layout(
        barmode="relative",
        title={"text": "Descomposición por instrumento (% ingreso)", "font": {"size": 13}},
        yaxis_title="% ingreso disponible",
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin={"t": 40, "b": 30, "l": 40, "r": 10},
        legend={"orientation": "h", "y": -0.25, "font": {"size": 10}},
        height=300,
    )
    fig_contrib.add_hline(y=0, line_dash="dot", line_color="#9CA3AF")

    # ── Tabla detallada ───────────────────────────────────────────────────────
    filas = []
    for q in res.quintiles:
        filas.append({
            "Quintil":       f"Q{q.quintil}",
            "Δ Ing. disp. (%)": f"{q.delta_ingreso_disponible_pct:+.2f}%",
            "Δ Ing. disp. (miles CLP/mes)": f"{q.delta_ingreso_disponible_abs:+.3f}",
            "Efecto IVA (%)": f"{q.contribucion_iva / _INGRESO_ANUAL_Q_LIST[q.quintil-1] * 100:+.3f}%",
            "Efecto IDPC (%)": f"{q.contribucion_idpc / _INGRESO_ANUAL_Q_LIST[q.quintil-1] * 100:+.3f}%",
            "Efecto Transf. (%)": f"{q.contribucion_transferencias / _INGRESO_ANUAL_Q_LIST[q.quintil-1] * 100:+.3f}%",
        })

    tabla = html.Div([
        dash_table.DataTable(
            data=filas,
            columns=[{"name": c, "id": c} for c in filas[0]],
            style_table={"overflowX": "auto"},
            style_header={"backgroundColor": COLORES["header"], "color": "white",
                          "fontWeight": "600", "fontSize": "0.80rem"},
            style_cell={"padding": "10px 14px", "fontSize": "0.82rem",
                        "fontFamily": "Inter, system-ui, sans-serif", "textAlign": "center"},
            style_data_conditional=[
                {"if": {"row_index": "odd"}, "backgroundColor": "#F9FAFB"},
                {"if": {"filter_query": "{Quintil} = 'Q1'"},
                 "backgroundColor": "#FEF3C7"},
            ],
        ),
    ])

    return kpis, fig_ingreso, fig_contrib, tabla


# ---------------------------------------------------------------------------
# Callback exportar reporte técnico HTML
# ---------------------------------------------------------------------------

@callback(
    Output("download-reporte", "data"),
    Input("btn-reporte", "n_clicks"),
    State("store-params", "data"),
    prevent_initial_call=True,
)
def exportar_reporte(_n: int, params: dict) -> dict:  # type: ignore[type-arg]
    if not _n:
        return no_update  # type: ignore[return-value]
    from modelo.reporte.generador import generar_reporte
    p = params or _DEFAULTS
    esc = _escenario_desde_sliders(
        p["iva"], p["idpc"], p["brecha_iva"], p["brecha_idpc"],
        p["consumo_gob"], p["inv_pub"], p["transferencias"],
        p["tpm"], p["ptf"], nombre="Escenario exportado",
    )
    html_content = generar_reporte(esc, horizonte=p["anios"])
    return {"content": html_content, "filename": "reporte_tecnico_fiscal.html", "type": "text/html"}


# ---------------------------------------------------------------------------
# Detalle al hacer clic en gráficos
# ---------------------------------------------------------------------------

@callback(
    Output("detalle-click", "children"),
    Output("detalle-click", "style"),
    Input("g-pib",        "clickData"),
    Input("g-deuda",      "clickData"),
    Input("g-balance",    "clickData"),
    Input("g-recaudacion","clickData"),
    State("store-params", "data"),
    prevent_initial_call=True,
)
def mostrar_detalle_click(cd_pib, cd_deuda, cd_balance, cd_rec, params):
    # Determinar cuál gráfico fue clickeado y extraer el año
    click = cd_pib or cd_deuda or cd_balance or cd_rec
    if not click:
        return no_update, no_update

    punto = click["points"][0]
    anio = punto.get("x")
    if anio is None:
        return no_update, no_update

    # Recalcular proyección para obtener todos los datos del año
    p = params or _DEFAULTS
    esc = _escenario_desde_sliders(
        p["iva"], p["idpc"], p["brecha_iva"], p["brecha_idpc"],
        p["consumo_gob"], p["inv_pub"], p["transferencias"],
        p["tpm"], p["ptf"],
    )
    lb  = linea_base(horizonte=p["anios"])
    sim = simular(esc, horizonte=p["anios"])

    # Buscar datos del año seleccionado
    datos_sim  = next((a for a in sim.anios  if a.anio == anio), None)
    datos_base = next((a for a in lb.anios   if a.anio == anio), None)
    if not datos_sim or not datos_base:
        return no_update, no_update

    def fila(etiqueta, val_esc, val_base, unidad=""):
        diff = val_esc - val_base
        color_diff = COLORES["ok"] if diff >= 0 else COLORES["peligro"]
        return html.Tr([
            html.Td(etiqueta, style={"padding": "6px 12px", "fontSize": "0.82rem", "color": "#374151", "fontWeight": "500"}),
            html.Td(f"{val_esc:+.2f}{unidad}" if unidad else f"{val_esc:.2f}",
                    style={"padding": "6px 12px", "fontSize": "0.82rem", "fontWeight": "700", "color": COLORES["header"], "textAlign": "right"}),
            html.Td(f"{val_base:.2f}{unidad}" if unidad else f"{val_base:.2f}",
                    style={"padding": "6px 12px", "fontSize": "0.82rem", "color": "#6B7280", "textAlign": "right"}),
            html.Td(f"{diff:+.2f}{unidad}" if unidad else f"{diff:+.2f}",
                    style={"padding": "6px 12px", "fontSize": "0.82rem", "fontWeight": "600",
                           "color": color_diff, "textAlign": "right"}),
        ], style={"borderBottom": f"1px solid {COLORES['borde']}", "backgroundColor": "white"})

    tabla = html.Table(style={"width": "100%", "borderCollapse": "collapse"}, children=[
        html.Thead(html.Tr([
            html.Th("Variable",     style={"padding": "8px 12px", "backgroundColor": COLORES["header"], "color": "white", "fontSize": "0.78rem", "textAlign": "left"}),
            html.Th("Escenario",    style={"padding": "8px 12px", "backgroundColor": COLORES["header"], "color": "white", "fontSize": "0.78rem", "textAlign": "right"}),
            html.Th("Línea base",   style={"padding": "8px 12px", "backgroundColor": COLORES["header"], "color": "white", "fontSize": "0.78rem", "textAlign": "right"}),
            html.Th("Diferencia",   style={"padding": "8px 12px", "backgroundColor": COLORES["header"], "color": "white", "fontSize": "0.78rem", "textAlign": "right"}),
        ])),
        html.Tbody([
            fila("PIB real Δ%",             datos_sim.pib_real_var,          datos_base.pib_real_var,         "%"),
            fila("PIB nominal (bn CLP)",     datos_sim.pib_nominal,           datos_base.pib_nominal,          ""),
            fila("Recaudación (bn CLP)",     datos_sim.recaudacion,           datos_base.recaudacion,          ""),
            fila("Gasto público (bn CLP)",   datos_sim.gasto,                 datos_base.gasto,                ""),
            fila("Balance fiscal (% PIB)",   datos_sim.balance_efectivo_pib,  datos_base.balance_efectivo_pib, "%"),
            fila("Deuda bruta (% PIB)",      datos_sim.deuda_pib,             datos_base.deuda_pib,            "%"),
            fila("Inflación",                datos_sim.inflacion,             datos_base.inflacion,            "%"),
            fila("Inv. privada Δ%",          datos_sim.inversion_privada_var, datos_base.inversion_privada_var,"%"),
        ]),
    ])

    panel = html.Div(style={
        "backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
        "border": f"2px solid {COLORES['esc1']}", "overflow": "hidden",
        "boxShadow": "0 4px 12px rgba(37,99,235,0.15)",
    }, children=[
        html.Div(style={
            "backgroundColor": COLORES["esc1"], "padding": "10px 16px",
            "display": "flex", "justifyContent": "space-between", "alignItems": "center",
        }, children=[
            html.Span(f"📊 Datos del año {anio}",
                      style={"color": "white", "fontWeight": "700", "fontSize": "0.92rem"}),
            html.Span("(clic en otro punto para actualizar)",
                      style={"color": "rgba(255,255,255,0.7)", "fontSize": "0.72rem"}),
        ]),
        tabla,
    ])

    estilo = {"display": "block", "marginTop": "12px"}
    return panel, estilo


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True, port=8050)
