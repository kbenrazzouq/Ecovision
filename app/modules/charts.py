"""Graphiques Plotly et tableaux """

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules.statistics import WASTE_CLASSES, display_name
from modules.theme import BORDER, MUTED, NEUTRAL, SUBTLE, TEXT, class_color
from modules.ui import fit

FONT = "Inter, -apple-system, 'Segoe UI', Roboto, sans-serif"

PLOT_CONFIG = {"displayModeBar": False}

GRID = "#EDF0EC"


def show(fig):
    st.plotly_chart(fig, config=PLOT_CONFIG, theme=None, **fit(st.plotly_chart))


def _layout(fig, height):
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=8, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=MUTED),
        hoverlabel=dict(font=dict(family=FONT, size=12), bgcolor="white", bordercolor=BORDER),
    )
    return fig


def _axes(fig):
    fig.update_xaxes(
        showgrid=False, tickfont=dict(color=MUTED, size=11),
        fixedrange=True, automargin=True,
    )
    fig.update_yaxes(
        showgrid=True, gridcolor=GRID, zeroline=False,
        tickfont=dict(color=SUBTLE, size=11), fixedrange=True, automargin=True,
    )


def category_chart(counts: dict, height: int = 300):
    """Barres horizontales, une par catégorie. `counts` : nom de classe -> nombre."""

    rows = sorted(
        ((name, counts.get(name, 0)) for name in WASTE_CLASSES),
        key=lambda row: row[1],
    )

    fig = go.Figure(go.Bar(
        x=[value for _, value in rows],
        y=[display_name(name) for name, _ in rows],
        orientation="h",
        marker=dict(color=[class_color(name) for name, _ in rows], cornerradius=3),
        text=[value for _, value in rows],
        textposition="outside",
        cliponaxis=False,
        textfont=dict(color=TEXT, size=12),
        hovertemplate="%{y} : %{x}<extra></extra>",
    ))

    _layout(fig, height)
    fig.update_layout(bargap=0.38)
    fig.update_xaxes(
        showgrid=True, gridcolor=GRID, zeroline=False,
        showline=False, tickfont=dict(color=SUBTLE, size=11),
        rangemode="tozero", fixedrange=True, automargin=True,
    )
    fig.update_yaxes(
        showgrid=False, ticks="", tickfont=dict(color=TEXT, size=12),
        fixedrange=True, automargin=True, ticklabelstandoff=10,
    )

    return fig


def plastic_donut(plastic: int, total: int, height: int = 280):
    """Part du plastique parmi l'ensemble des déchets détectés."""

    other = max(total - plastic, 0)
    share = plastic / total * 100 if total else 0

    fig = go.Figure(go.Pie(
        labels=["Plastique", "Autres déchets"],
        values=[plastic, other],
        hole=0.68,
        sort=False,
        direction="clockwise",
        marker=dict(
            colors=[class_color("plastic"), NEUTRAL],
            line=dict(color="#FFFFFF", width=2),
        ),
        textinfo="none",
        hovertemplate="%{label} : %{value} (%{percent})<extra></extra>",
    ))

    _layout(fig, height)
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        legend=dict(orientation="h", y=-0.02, x=0.5, xanchor="center",
                    font=dict(size=12, color=MUTED)),
        annotations=[dict(
            text=f"<b>{share:.0f}%</b><br><span style='font-size:11px'>plastique</span>",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=26, color=TEXT, family=FONT),
        )],
    )

    return fig


def _grouped_bars(labels, totals, plastics, height, total_name):

    fig = go.Figure()

    fig.add_bar(
        x=labels, y=totals, name=total_name,
        marker=dict(color=NEUTRAL, cornerradius=3),
        hovertemplate="%{x}<br>" + total_name + " : %{y}<extra></extra>",
    )

    fig.add_bar(
        x=labels, y=plastics, name="Plastique",
        marker=dict(color=class_color("plastic"), cornerradius=3),
        hovertemplate="%{x}<br>Plastique : %{y}<extra></extra>",
    )

    _layout(fig, height)
    fig.update_layout(
        barmode="group", bargap=0.35, bargroupgap=0.08,
        legend=dict(orientation="h", y=1.12, x=0, font=dict(size=12, color=MUTED)),
        margin=dict(l=0, r=8, t=28, b=0),
    )
    _axes(fig)

    return fig


def comparison_chart(df, height: int = 300):
    """Total et plastique pour chaque analyse ."""

    df = df.tail(12)

    labels = [
        (s if len(s) <= 18 else s[:16] + "…")
        for s in df["source"].astype(str)
    ]

    return _grouped_bars(labels, df["total"], df["plastic"], height, "Toutes détections")


def environment_chart(env_df, height: int = 300):
    """Total et plastique pour chaque milieu surveillé."""

    return _grouped_bars(
        list(env_df["environment"]), env_df["total"], env_df["plastic"],
        height, "Toutes détections",
    )


def trend_chart(df, height: int = 300):
    """Part de plastique de chaque analyse, au fil du temps."""

    dates = pd.to_datetime(df["date"], errors="coerce")

    fig = go.Figure(go.Scatter(
        x=dates,
        y=df["plastic_ratio"],
        mode="lines+markers",
        line=dict(color=class_color("plastic"), width=2),
        marker=dict(size=8, color=class_color("plastic"),
                    line=dict(color="#FFFFFF", width=1.5)),
        customdata=df["source"].astype(str),
        hovertemplate="%{customdata}<br>%{y:.1f}% de plastique<extra></extra>",
    ))

    _layout(fig, height)
    _axes(fig)
    fig.update_yaxes(range=[0, 100], ticksuffix="%")

    return fig


# ---------------------------------------------------------
# Tableaux
# ---------------------------------------------------------

def history_table(df):
    """Historique des analyses mis en forme."""

    st.dataframe(
        df,
        hide_index=True,
        column_order=[
            "date", "source", "type", "environment", "location",
            "total", "plastic", "plastic_ratio", "level", "average_confidence",
        ],
        column_config={
            "date": st.column_config.TextColumn("Date"),
            "source": st.column_config.TextColumn("Source"),
            "type": st.column_config.TextColumn("Type", width="small"),
            "environment": st.column_config.TextColumn("Milieu", width="small"),
            "location": st.column_config.TextColumn("Lieu"),
            "total": st.column_config.NumberColumn("Détections", format="%d"),
            "plastic": st.column_config.NumberColumn("Plastique", format="%d"),
            "plastic_ratio": st.column_config.ProgressColumn(
                "Part de plastique", min_value=0, max_value=100, format="%.1f%%"
            ),
            "level": st.column_config.TextColumn("Niveau", width="small"),
            "average_confidence": st.column_config.NumberColumn(
                "Confiance moy.", format="%.1f%%"
            ),
        },
        **fit(st.dataframe),
    )


def detections_table(df):
    """Détections d'une image ."""

    view = df.copy()
    view["class_name"] = view["class_name"].map(display_name)
    view = view.sort_values("confidence", ascending=False)

    st.dataframe(
        view,
        hide_index=True,
        column_order=["class_name", "confidence"],
        column_config={
            "class_name": st.column_config.TextColumn("Catégorie"),
            "confidence": st.column_config.ProgressColumn(
                "Confiance", min_value=0.0, max_value=1.0, format="%.2f"
            ),
        },
        height=260,
        **fit(st.dataframe),
    )
