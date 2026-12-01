import streamlit as st

from modules import charts, ui
from modules.report import build_report
from modules.statistics import (
    by_environment,
    class_totals,
    clear_history,
    export_dataframe,
    history_dataframe,
    summarize_history,
)
from modules.theme import class_color

ui.setup_page("Analyses environnementales")

ui.page_header(
    "Analyses environnementales",
    "Évolution et comparaison de la pollution plastique selon les analyses "
    "et les milieux."
)

history = st.session_state.history

if not history:

    ui.empty_state(
        "Aucune donnée disponible",
        "Analysez une image ou une vidéo pour voir les statistiques "
        "et les comparaisons ici.",
        "chart"
    )

    st.stop()


df = history_dataframe(history)
summary = summarize_history(history)
env_df = by_environment(history)


# =========================================================
# INDICATEURS CLÉS
# =========================================================

k1, k2, k3, k4 = st.columns(4, gap="medium")

with k1:
    ui.kpi("Analyses", len(history), "Images et vidéos")

with k2:
    ui.kpi("Détections", f"{summary['total']:,}", "Toutes catégories de déchets")

with k3:
    ui.kpi(
        "Part de plastique",
        f"{summary['plastic_ratio']:.1f}%" if summary["total"] else "—",
        "Estimée à partir des détections",
        color=class_color("plastic")
    )

with k4:
    ui.kpi(
        "Confiance moyenne",
        f"{summary['average_confidence']:.1f}%" if summary["total"] else "—",
        "Pondérée par les détections"
    )

ui.gap(24)


# =========================================================
# GRAPHIQUES
# =========================================================

left, right = st.columns(2, gap="medium")

with left:

    with ui.panel(
        "Détections par catégorie",
        "Cumul de toutes les analyses.",
        height=420
    ):
        charts.show(charts.category_chart(class_totals(history), height=310))

with right:

    with ui.panel(
        "Pollution par milieu",
        "Détections totales et plastique pour chaque milieu.",
        height=420
    ):

        if env_df["analyses"].sum():
            charts.show(charts.environment_chart(env_df, height=310))

ui.gap(16)

left, right = st.columns(2, gap="medium")

with left:

    with ui.panel(
        "Évolution de la part de plastique",
        "Part de plastique de chaque analyse, dans l'ordre chronologique.",
        height=420
    ):
        charts.show(charts.trend_chart(df, height=310))

with right:

    with ui.panel(
        "Comparaison des analyses",
        "Détections totales et plastique (12 dernières analyses).",
        height=420
    ):
        charts.show(charts.comparison_chart(df, height=310))

ui.gap(24)


# =========================================================
# HISTORIQUE ET EXPORTS
# =========================================================

ui.section(
    "Historique des analyses",
    "Toutes les analyses enregistrées. Elles sont conservées entre deux sessions."
)

b1, b2, b3, _ = st.columns([1.2, 1.2, 1.2, 3], gap="small")

with b1:
    st.download_button(
        "Exporter en CSV",
        data=export_dataframe(history).to_csv(index=False).encode("utf-8-sig"),
        file_name="ecovision_historique.csv",
        mime="text/csv",
        icon=":material/download:",
        **ui.fit(st.download_button)
    )

with b2:
    st.download_button(
        "Rapport (HTML)",
        data=build_report(history).encode("utf-8"),
        file_name="ecovision_rapport.html",
        mime="text/html",
        icon=":material/description:",
        **ui.fit(st.download_button)
    )

with b3:
    with st.popover(
        "Effacer l'historique",
        icon=":material/delete:",
        **ui.fit(st.popover)
    ):
        st.write("Toutes les analyses enregistrées seront supprimées.")

        if st.button("Confirmer la suppression", type="primary"):
            clear_history()
            st.rerun()

ui.gap(8)

charts.history_table(df.iloc[::-1])

ui.gap(8)

ui.note(
    "Pour les vidéos, les objets sont comptés une seule fois grâce au suivi. "
    "Le niveau de pollution est indicatif : aucune (0 plastique), faible (1-2), "
    "modérée (3-5), élevée (6-10), critique (plus de 10)."
)
