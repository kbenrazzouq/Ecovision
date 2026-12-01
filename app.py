import streamlit as st

from modules import charts, ui
from modules.statistics import (
    ENVIRONMENT_DESCRIPTIONS,
    by_environment,
    class_totals,
    export_dataframe,
    history_dataframe,
    level_color,
    summarize_history,
)
from modules.theme import class_color

ui.setup_page("Tableau de bord")

history = st.session_state.history
summary = summarize_history(history)
has_data = summary["total"] > 0


# =========================================================
# EN-TÊTE
# =========================================================

ui.page_header(
    "Tableau de bord",
    "Surveillance de la pollution et des déchets plastiques : vue d'ensemble "
    "des analyses réalisées."
)


# =========================================================
# INDICATEURS CLÉS
# =========================================================

k1, k2, k3, k4 = st.columns(4, gap="medium")

with k1:
    ui.kpi("Analyses", len(history), "Images et vidéos traitées")

with k2:
    ui.kpi("Détections", f"{summary['total']:,}", "Toutes catégories de déchets")

with k3:
    ui.kpi(
        "Plastique",
        f"{summary['plastic']:,}",
        "Objets en plastique détectés",
        color=class_color("plastic")
    )

with k4:
    ui.kpi(
        "Part de plastique",
        f"{summary['plastic_ratio']:.1f}%" if has_data else "—",
        "Parmi toutes les détections"
    )

ui.gap(24)


# =========================================================
# RÉPARTITION PAR CATÉGORIE ET PART DU PLASTIQUE
# =========================================================

left, right = st.columns([1.55, 1], gap="large")

with left:

    with ui.panel(
        "Détections par catégorie",
        "Cumul de toutes les analyses.",
        height=420
    ):

        if has_data:
            charts.show(charts.category_chart(class_totals(history), height=310))
        else:
            ui.empty_state(
                "Aucune détection",
                "Lancez l'analyse d'une image ou d'une vidéo pour voir la "
                "répartition des déchets.",
                "chart",
                height=310
            )

with right:

    with ui.panel(
        "Part du plastique",
        "Plastique face aux autres déchets.",
        height=420
    ):

        if has_data:

            charts.show(
                charts.plastic_donut(summary["plastic"], summary["total"], height=270)
            )

            last = history[-1]
            ui.note(
                f"Dernière analyse : <b style=\"color:{level_color(last.get('level', ''))}\">"
                f"pollution {str(last.get('level', '—')).lower()}</b> "
                f"({last.get('plastic', 0)} objet(s) en plastique)."
            )

        else:
            ui.empty_state(
                "Pas encore de données",
                "La part du plastique apparaîtra après la première analyse.",
                "chart",
                height=310
            )

ui.gap(24)


# =========================================================
# ANALYSES RÉCENTES
# =========================================================

title_col, action_col = st.columns([5, 1.3], vertical_alignment="bottom")

with title_col:
    ui.section("Analyses récentes", "Les dix dernières analyses.")

with action_col:

    if history:
        st.download_button(
            "Exporter en CSV",
            data=export_dataframe(history).to_csv(index=False).encode("utf-8-sig"),
            file_name="ecovision_historique.csv",
            mime="text/csv",
            icon=":material/download:",
            **ui.fit(st.download_button)
        )

if history:
    charts.history_table(history_dataframe(history).tail(10).iloc[::-1])
else:
    ui.empty_state(
        "Aucune analyse",
        "Importez une image ou une vidéo depuis le menu de gauche pour "
        "commencer la surveillance.",
        "image"
    )

ui.gap(28)


# =========================================================
# MILIEUX SURVEILLÉS
# =========================================================

ui.section(
    "Milieux surveillés",
    "Résultats cumulés selon le milieu choisi lors de chaque analyse."
)

env_df = by_environment(history)

for col, (_, row) in zip(st.columns(4, gap="medium"), env_df.iterrows()):

    with col:

        if row["analyses"]:
            detail = (
                f"{int(row['analyses'])} analyse(s) · {int(row['plastic'])} "
                f"plastique(s) · {row['plastic_ratio']:.0f}%"
            )
        else:
            detail = "Aucune analyse"

        description = ENVIRONMENT_DESCRIPTIONS.get(row["environment"], "")

        ui.html(f"""
        <div class="info-card">
            <div class="info-title">{row['environment']}</div>
            <div class="info-text">{description}</div>
            <div class="info-text"><b>{detail}</b></div>
        </div>
        """)
