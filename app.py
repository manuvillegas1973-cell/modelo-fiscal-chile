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


def _tarjeta_kpi(titulo: str, valor: str, subtitulo: str = "", alerta: bool = False) -> html.Div:
    color_borde = COLORES["peligro"] if alerta else COLORES["borde"]
    color_valor = COLORES["peligro"] if alerta else COLORES["header"]
    return html.Div(style={
        "backgroundColor": COLORES["tarjeta"], "borderRadius": "10px",
        "padding": "14px 16px", "border": f"2px solid {color_borde}",
        "boxShadow": "0 1px 3px rgba(0,0,0,.06)",
    }, children=[
        html.P(titulo, style={
            "margin": "0 0 4px", "fontSize": "0.70rem", "color": "#6B7280",
            "fontWeight": "600", "textTransform": "uppercase", "letterSpacing": "0.05em",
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

app = Dash(__name__, title="Panel Macro-Fiscal Chile", suppress_callback_exceptions=True)
server = app.server  # expone el Flask subyacente para gunicorn

# Store para escenarios guardados: lista de dicts serializables
_STORE_INIT: list = []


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
                html.Div("IVA (%)", style=LABEL_STYLE),
                dcc.Slider(id="sl-iva", min=15, max=25, step=0.5, value=19,
                           marks={i: str(i) for i in range(15, 26, 2)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                html.Div("IDPC — Imp. Primera Categoría (%)", style=LABEL_STYLE),
                dcc.Slider(id="sl-idpc", min=18, max=35, step=0.5, value=27,
                           marks={i: str(i) for i in range(18, 36, 3)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                html.Div("Cierre brecha IVA (%)", style=LABEL_STYLE),
                dcc.Slider(id="sl-brecha-iva", min=0, max=100, step=5, value=0,
                           marks={0: "0", 50: "50", 100: "100"},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                html.Div("Cierre brecha IDPC (%)", style=LABEL_STYLE),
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
                html.Div("Δ Consumo gobierno (pp PIB)", style=LABEL_STYLE),
                dcc.Slider(id="sl-consumo-gob", min=-3, max=3, step=0.25, value=0,
                           marks={i: str(i) for i in range(-3, 4)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                html.Div("Δ Inversión pública (pp PIB)", style=LABEL_STYLE),
                dcc.Slider(id="sl-inv-pub", min=-3, max=3, step=0.25, value=0,
                           marks={i: str(i) for i in range(-3, 4)},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                html.Div("Δ Transferencias (pp PIB)", style=LABEL_STYLE),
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
                html.Div("TPM (%)", style=LABEL_STYLE),
                dcc.Slider(id="sl-tpm", min=0.5, max=12, step=0.25, value=4.5,
                           marks={i: str(i) for i in [1, 3, 4.5, 6, 9, 12]},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                html.Div("Δ PTF anual (pp)", style=LABEL_STYLE),
                dcc.Slider(id="sl-ptf", min=-1, max=1, step=0.05, value=0,
                           marks={-1: "-1", -0.5: "-0.5", 0: "0", 0.5: "0.5", 1: "1"},
                           tooltip={"placement": "bottom", "always_visible": True}),
            ]),
            html.Div(style=SLIDER_STYLE, children=[
                html.Div("Horizonte de proyección (años)", style=LABEL_STYLE),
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


app.layout = html.Div(
    style={"fontFamily": "Inter, system-ui, sans-serif", "backgroundColor": COLORES["fondo"], "minHeight": "100vh"},
    children=[

        # Header
        html.Div(
            style={"backgroundColor": COLORES["header"], "color": "white",
                   "padding": "14px 28px", "display": "flex", "alignItems": "center", "gap": "14px"},
            children=[
                html.Span("🇨🇱", style={"fontSize": "1.8rem"}),
                html.Div([
                    html.H1("Panel de Simulación de Políticas Públicas — Chile",
                            style={"margin": 0, "fontSize": "1.25rem", "fontWeight": "700"}),
                    html.P("Modelo macro-fiscal semi-estructural · Línea base: IFP 4T25 DIPRES · Fase 5",
                           style={"margin": 0, "fontSize": "0.75rem", "opacity": "0.75"}),
                ]),
                html.Div(
                    style={"marginLeft": "auto", "fontSize": "0.72rem", "opacity": "0.65", "textAlign": "right"},
                    children=[
                        f"PIB base 2026: ${P.PIB_NOMINAL_2026:,.1f} bn CLP",
                        html.Br(),
                        f"Deuda: {P.DEUDA_PIB_2026 * 100:.1f}% PIB · Ingresos: {P.INGRESOS_PIB_2026 * 100:.1f}% PIB",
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
    Input("tabs", "value"),
)
def render_tab(tab: str) -> tuple:  # type: ignore[type-arg]
    sim   = _SHOW       if tab == "tab-sim"   else _HIDE
    comp  = _SHOW_BLOCK if tab == "tab-comp"  else _HIDE
    tabla = _SHOW_BLOCK if tab == "tab-tabla" else _HIDE
    dist  = _SHOW_BLOCK if tab == "tab-dist"  else _HIDE
    return sim, comp, tabla, dist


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
                     f"Suma diferencias {anios} años"),
        _tarjeta_kpi("Deuda/PIB año final",      f"{ult_sim.deuda_pib:.1f}%",
                     f"Meta: 45% · base: {ult_lb.deuda_pib:.1f}%",
                     alerta=ult_sim.deuda_pib > 45),
        _tarjeta_kpi("Balance fiscal año final", f"{ult_sim.balance_efectivo_pib:.1f}%",
                     f"Base: {ult_lb.balance_efectivo_pib:.1f}% PIB",
                     alerta=ult_sim.balance_efectivo_pib < -3),
        _tarjeta_kpi("ΔRecaudación acumulada",   f"{rec_acum_delta:+.1f} bn",
                     f"Billones CLP · {anios} años"),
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
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True, port=8050)
