"""
Industrial Smart Monitoring Dashboard — Industry 4.0
Run: python src/dashboard.py
Then open: http://127.0.0.1:8050
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import pandas as pd
import numpy as np
from datetime import datetime

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

from dash import Dash, html, dcc, Input, Output, callback
import dash_bootstrap_components as dbc

from simulator import simulate, compute_oee
from analyzer import detect_anomalies, compute_kpis, rolling_health_score


# ─── Data preparation ────────────────────────────────────────────────────────

print("Generating production data...")
RAW_DF = simulate(days=30)
RAW_DF = detect_anomalies(RAW_DF)
RAW_DF = rolling_health_score(RAW_DF)
OEE_DF = compute_oee(RAW_DF)
print(f"Ready — {len(RAW_DF):,} records loaded.\n")

MACHINES = sorted(RAW_DF["machine_id"].unique())
DATE_MIN = RAW_DF["timestamp"].min().date()
DATE_MAX = RAW_DF["timestamp"].max().date()

# ─── Colour palette ──────────────────────────────────────────────────────────

COLORS = {
    "bg":          "#0d1117",
    "card":        "#161b22",
    "border":      "#21262d",
    "primary":     "#58a6ff",
    "success":     "#3fb950",
    "warning":     "#d29922",
    "danger":      "#f85149",
    "text":        "#c9d1d9",
    "muted":       "#8b949e",
    "machines":    px.colors.qualitative.Plotly,
}

PLOT_LAYOUT = dict(
    paper_bgcolor=COLORS["card"],
    plot_bgcolor=COLORS["card"],
    font=dict(color=COLORS["text"], size=12),
    margin=dict(l=40, r=20, t=40, b=40),
    legend=dict(bgcolor=COLORS["card"], bordercolor=COLORS["border"]),
)


# ─── Helper components ───────────────────────────────────────────────────────

def kpi_card(title: str, value, unit: str = "", color: str = "primary", icon: str = ""):
    return dbc.Card([
        dbc.CardBody([
            html.P(f"{icon} {title}", className="mb-1",
                   style={"color": COLORS["muted"], "fontSize": "0.75rem", "textTransform": "uppercase"}),
            html.H3(f"{value}{unit}", style={"color": COLORS[color], "fontWeight": "bold", "margin": 0}),
        ])
    ], style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}", "borderRadius": "8px"})


# ─── App layout ──────────────────────────────────────────────────────────────

app = Dash(__name__, external_stylesheets=[dbc.themes.DARKLY], title="Industrial Dashboard")

app.layout = dbc.Container([

    # Header
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H2("⚙ Industrial Smart Monitoring Dashboard",
                        style={"color": COLORS["primary"], "marginBottom": "4px"}),
                html.P("Industry 4.0 | Production Line Supervision | Real-Time Analytics",
                       style={"color": COLORS["muted"], "margin": 0, "fontSize": "0.85rem"}),
            ])
        ], width=8),
        dbc.Col([
            html.Div(id="live-clock",
                     style={"color": COLORS["muted"], "textAlign": "right", "paddingTop": "12px"}),
            dcc.Interval(id="clock-interval", interval=1000),
        ], width=4),
    ], className="mb-3 mt-3 align-items-center"),

    # Filters
    dbc.Card([
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.Label("Machine", style={"color": COLORS["muted"], "fontSize": "0.8rem"}),
                    dcc.Dropdown(
                        id="machine-filter",
                        options=[{"label": "All Machines", "value": "ALL"}] +
                                [{"label": m, "value": m} for m in MACHINES],
                        value="ALL", clearable=False,
                        style={"backgroundColor": COLORS["bg"], "color": COLORS["text"]},
                    ),
                ], width=3),
                dbc.Col([
                    html.Label("Date Range", style={"color": COLORS["muted"], "fontSize": "0.8rem"}),
                    dcc.DatePickerRange(
                        id="date-filter",
                        min_date_allowed=DATE_MIN, max_date_allowed=DATE_MAX,
                        start_date=DATE_MIN, end_date=DATE_MAX,
                        style={"width": "100%"},
                    ),
                ], width=5),
                dbc.Col([
                    html.Label("Shift", style={"color": COLORS["muted"], "fontSize": "0.8rem"}),
                    dcc.Dropdown(
                        id="shift-filter",
                        options=[
                            {"label": "All Shifts", "value": "ALL"},
                            {"label": "Morning (06-14h)", "value": "morning"},
                            {"label": "Afternoon (14-22h)", "value": "afternoon"},
                            {"label": "Night (22-06h)", "value": "night"},
                        ],
                        value="ALL", clearable=False,
                        style={"backgroundColor": COLORS["bg"]},
                    ),
                ], width=4),
            ], align="center"),
        ])
    ], style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}", "borderRadius": "8px", "marginBottom": "16px"}),

    # KPI Cards
    dbc.Row(id="kpi-row", className="mb-3 g-2"),

    # Row 1: Production timeline + OEE gauge
    dbc.Row([
        dbc.Col(dcc.Graph(id="production-timeline", style={"height": "320px"}), width=8),
        dbc.Col(dcc.Graph(id="oee-gauge",            style={"height": "320px"}), width=4),
    ], className="mb-3"),

    # Row 2: Temperature heatmap + Defect rate
    dbc.Row([
        dbc.Col(dcc.Graph(id="temp-heatmap",  style={"height": "300px"}), width=6),
        dbc.Col(dcc.Graph(id="defect-chart",  style={"height": "300px"}), width=6),
    ], className="mb-3"),

    # Row 3: Anomaly scatter + Health score
    dbc.Row([
        dbc.Col(dcc.Graph(id="anomaly-scatter", style={"height": "300px"}), width=7),
        dbc.Col(dcc.Graph(id="health-score",    style={"height": "300px"}), width=5),
    ], className="mb-3"),

    # Row 4: Energy consumption + Shift comparison
    dbc.Row([
        dbc.Col(dcc.Graph(id="energy-chart",  style={"height": "280px"}), width=6),
        dbc.Col(dcc.Graph(id="shift-radar",   style={"height": "280px"}), width=6),
    ], className="mb-3"),

    # Anomaly alerts table
    dbc.Card([
        dbc.CardHeader(html.H6("⚠ Recent Anomaly Alerts", style={"color": COLORS["danger"], "margin": 0}),
                       style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}"}),
        dbc.CardBody(html.Div(id="anomaly-table")),
    ], style={"background": COLORS["card"], "border": f"1px solid {COLORS['border']}", "borderRadius": "8px", "marginBottom": "20px"}),

], fluid=True, style={"backgroundColor": COLORS["bg"], "minHeight": "100vh", "fontFamily": "Segoe UI, sans-serif"})


# ─── Callbacks ───────────────────────────────────────────────────────────────

def _filter(machine, start_date, end_date, shift):
    df = RAW_DF.copy()
    if machine != "ALL":
        df = df[df["machine_id"] == machine]
    if start_date:
        df = df[df["timestamp"].dt.date >= pd.to_datetime(start_date).date()]
    if end_date:
        df = df[df["timestamp"].dt.date <= pd.to_datetime(end_date).date()]
    if shift != "ALL":
        df = df[df["shift"] == shift]
    return df


@callback(Output("live-clock", "children"), Input("clock-interval", "n_intervals"))
def update_clock(_):
    return f"Last update: {datetime.now().strftime('%Y-%m-%d  %H:%M:%S')}"


@callback(
    Output("kpi-row", "children"),
    Output("production-timeline", "figure"),
    Output("oee-gauge", "figure"),
    Output("temp-heatmap", "figure"),
    Output("defect-chart", "figure"),
    Output("anomaly-scatter", "figure"),
    Output("health-score", "figure"),
    Output("energy-chart", "figure"),
    Output("shift-radar", "figure"),
    Output("anomaly-table", "children"),
    Input("machine-filter", "value"),
    Input("date-filter",    "start_date"),
    Input("date-filter",    "end_date"),
    Input("shift-filter",   "value"),
)
def update_all(machine, start_date, end_date, shift):
    df = _filter(machine, start_date, end_date, shift)
    if df.empty:
        empty = go.Figure()
        empty.update_layout(**PLOT_LAYOUT, title="No data for selected filters")
        return [], empty, empty, empty, empty, empty, empty, empty, empty, html.P("No data")

    kpis = compute_kpis(df)

    # ── KPI Cards ──────────────────────────────────────────────────
    cards = [
        dbc.Col(kpi_card("Production",    f"{kpis['total_production']:,}", " pcs", "success",  "📦"), width=2),
        dbc.Col(kpi_card("Quality Rate",  f"{kpis['quality_rate']}",        "%",   "primary",  "✅"), width=2),
        dbc.Col(kpi_card("Defect Rate",   f"{kpis['defect_rate_pct']}",     "%",   "warning",  "⚠"), width=2),
        dbc.Col(kpi_card("Downtime",      f"{kpis['downtime_hours']}",      " h",  "danger",   "⏱"), width=2),
        dbc.Col(kpi_card("Anomalies",     f"{kpis['anomaly_alerts']}",      "",    "danger",   "🔴"), width=2),
        dbc.Col(kpi_card("Energy",        f"{kpis['energy_kwh']:,}",        " kWh","muted",    "⚡"), width=2),
    ]

    # ── Production Timeline ─────────────────────────────────────────
    prod_daily = (
        df.groupby([df["timestamp"].dt.date, "machine_id"])["production_count"]
        .sum().reset_index()
    )
    prod_daily.columns = ["date", "machine_id", "production_count"]
    fig_prod = px.area(
        prod_daily, x="date", y="production_count", color="machine_id",
        title="Daily Production by Machine",
        color_discrete_sequence=COLORS["machines"],
    )
    fig_prod.update_layout(**PLOT_LAYOUT)

    # ── OEE Gauge ──────────────────────────────────────────────────
    oee_val = OEE_DF["oee"].mean()
    fig_oee = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=round(oee_val, 1),
        delta={"reference": 85, "valueformat": ".1f"},
        title={"text": "Overall OEE (%)", "font": {"color": COLORS["text"]}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": COLORS["muted"]},
            "bar":  {"color": COLORS["primary"]},
            "steps": [
                {"range": [0,  60], "color": "#2d1b1b"},
                {"range": [60, 85], "color": "#2d2a1b"},
                {"range": [85,100], "color": "#1b2d1b"},
            ],
            "threshold": {"line": {"color": COLORS["success"], "width": 3}, "value": 85},
        },
        number={"font": {"color": COLORS["primary"]}, "suffix": "%"},
    ))
    fig_oee.update_layout(**PLOT_LAYOUT, height=300)

    # ── Temperature Heatmap ─────────────────────────────────────────
    temp_pivot = (
        df.groupby([df["timestamp"].dt.hour, "machine_id"])["temperature"]
        .mean().unstack(fill_value=0)
    )
    fig_temp = go.Figure(go.Heatmap(
        z=temp_pivot.values, x=temp_pivot.columns, y=temp_pivot.index,
        colorscale="RdYlGn_r", colorbar=dict(title="°C", tickfont=dict(color=COLORS["text"])),
        hovertemplate="Machine: %{x}<br>Hour: %{y}h<br>Temp: %{z:.1f}°C<extra></extra>",
    ))
    fig_temp.update_layout(**PLOT_LAYOUT, title="Avg Temperature by Hour & Machine",
                           xaxis_title="Machine", yaxis_title="Hour of Day")

    # ── Defect Rate ─────────────────────────────────────────────────
    defect_daily = df.groupby(df["timestamp"].dt.date)["defect_rate"].mean().reset_index()
    defect_daily.columns = ["date", "defect_rate"]
    fig_defect = px.bar(defect_daily, x="date", y="defect_rate",
                        title="Daily Average Defect Rate (%)",
                        color="defect_rate", color_continuous_scale="Reds")
    fig_defect.update_layout(**PLOT_LAYOUT)
    fig_defect.add_hline(y=3, line_dash="dash", line_color=COLORS["warning"],
                         annotation_text="Threshold 3%", annotation_font_color=COLORS["warning"])

    # ── Anomaly Scatter ─────────────────────────────────────────────
    fig_anom = px.scatter(
        df, x="timestamp", y="temperature", color="risk_level",
        symbol="machine_id", size="defect_rate",
        color_discrete_map={"LOW": COLORS["success"], "MEDIUM": COLORS["warning"], "HIGH": COLORS["danger"]},
        title="Anomaly Risk Map (Temperature vs Time)",
        hover_data=["machine_id", "speed_rpm", "energy_kwh"],
    )
    fig_anom.update_layout(**PLOT_LAYOUT)

    # ── Machine Health Score ────────────────────────────────────────
    health_latest = (
        df.groupby("machine_id")
        .apply(lambda g: g.sort_values("timestamp").iloc[-1]["health_score"])
        .reset_index(name="health_score")
    )
    fig_health = go.Figure(go.Bar(
        x=health_latest["machine_id"], y=health_latest["health_score"],
        marker_color=[COLORS["danger"] if v < 50 else COLORS["warning"] if v < 75 else COLORS["success"]
                      for v in health_latest["health_score"]],
        text=[f"{v:.0f}%" for v in health_latest["health_score"]],
        textposition="outside",
    ))
    fig_health.update_layout(**PLOT_LAYOUT, title="Current Machine Health Score",
                             yaxis=dict(range=[0, 110]), yaxis_title="Health (%)")

    # ── Energy Consumption ──────────────────────────────────────────
    energy_daily = df.groupby([df["timestamp"].dt.date, "machine_id"])["energy_kwh"].sum().reset_index()
    energy_daily.columns = ["date", "machine_id", "energy_kwh"]
    fig_energy = px.line(energy_daily, x="date", y="energy_kwh", color="machine_id",
                         title="Daily Energy Consumption (kWh)",
                         color_discrete_sequence=COLORS["machines"])
    fig_energy.update_layout(**PLOT_LAYOUT)

    # ── Shift Radar ─────────────────────────────────────────────────
    shift_stats = df.groupby("shift").agg(
        production=("production_count", "mean"),
        quality=("defect_rate", lambda x: 100 - x.mean()),
        energy_eff=("energy_kwh", lambda x: 100 - (x.mean() / x.max() * 100)),
        availability=("downtime_min", lambda x: 100 - (x.mean() / 15 * 100)),
    ).reset_index()
    categories = ["production_norm", "quality", "energy_eff", "availability"]
    shift_stats["production_norm"] = (
        shift_stats["production"] / shift_stats["production"].max() * 100
    )

    fig_radar = go.Figure()
    shift_colors = {"morning": COLORS["primary"], "afternoon": COLORS["warning"], "night": COLORS["muted"]}
    for _, row in shift_stats.iterrows():
        vals = [row["production_norm"], row["quality"], row["energy_eff"], row["availability"]]
        vals += vals[:1]
        fig_radar.add_trace(go.Scatterpolar(
            r=vals,
            theta=["Production", "Quality", "Energy Eff.", "Availability", "Production"],
            fill="toself", name=row["shift"],
            line_color=shift_colors.get(row["shift"], COLORS["primary"]),
        ))
    fig_radar.update_layout(**PLOT_LAYOUT, title="Shift Performance Radar",
                            polar=dict(
                                bgcolor=COLORS["card"],
                                angularaxis=dict(color=COLORS["muted"]),
                                radialaxis=dict(color=COLORS["muted"], range=[0, 100]),
                            ))

    # ── Anomaly Table ───────────────────────────────────────────────
    anomalies = (
        df[df["is_anomaly"]]
        .sort_values("timestamp", ascending=False)
        .head(10)[["timestamp", "machine_id", "temperature", "defect_rate", "risk_level", "anomaly_score"]]
    )
    if anomalies.empty:
        table = html.P("No anomalies detected in current selection.", style={"color": COLORS["success"]})
    else:
        rows = []
        for _, r in anomalies.iterrows():
            color = COLORS["danger"] if r["risk_level"] == "HIGH" else COLORS["warning"]
            rows.append(html.Tr([
                html.Td(str(r["timestamp"])[:16]),
                html.Td(r["machine_id"], style={"color": COLORS["primary"]}),
                html.Td(f"{r['temperature']:.1f}°C"),
                html.Td(f"{r['defect_rate']:.2f}%"),
                html.Td(r["risk_level"], style={"color": color, "fontWeight": "bold"}),
                html.Td(f"{r['anomaly_score']:.3f}"),
            ]))
        table = html.Table([
            html.Thead(html.Tr([
                html.Th(h) for h in ["Timestamp", "Machine", "Temperature", "Defect Rate", "Risk", "Score"]
            ], style={"color": COLORS["muted"]})),
            html.Tbody(rows),
        ], style={"width": "100%", "borderCollapse": "collapse", "color": COLORS["text"],
                  "fontSize": "0.85rem"})

    return cards, fig_prod, fig_oee, fig_temp, fig_defect, fig_anom, fig_health, fig_energy, fig_radar, table


# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Starting Industrial Dashboard at http://127.0.0.1:8050")
    app.run(debug=False, host="127.0.0.1", port=8050)
