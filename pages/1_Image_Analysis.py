import io

import streamlit as st
from PIL import Image

from modules import charts, ui
from modules.detector import MODEL_PATH, WasteDetector
from modules.statistics import (
    ENVIRONMENTS,
    calculate_statistics,
    count_by_class,
    detections_to_dataframe,
    level_color,
    record_analysis,
)
from modules.theme import class_color

ui.setup_page("Analyse d'image")

ui.page_header(
    "Analyse d'image",
    "Importez une photo pour détecter et classer les déchets visibles, "
    "en particulier le plastique."
)

if not MODEL_PATH.exists():

    ui.empty_state(
        "Modèle introuvable",
        "Copiez les poids entraînés (best.pt) dans le dossier models/, "
        "puis rechargez la page.",
        "alert"
    )

    st.stop()


@st.cache_resource
def load_detector(path):

    return WasteDetector(path)


detector = load_detector(str(MODEL_PATH))


left, right = st.columns([1, 2.2], gap="large")


# =========================================================
# PARAMÈTRES
# =========================================================

with left:

    with ui.panel("Paramètres", "Choisissez une image et réglez la détection."):

        uploaded = st.file_uploader(
            "Image",
            type=["jpg", "jpeg", "png", "webp"],
            label_visibility="collapsed"
        )

        environment = st.selectbox(
            "Milieu surveillé",
            ENVIRONMENTS,
            help="Permet de comparer la pollution entre les milieux."
        )

        location = st.text_input(
            "Lieu (facultatif)",
            placeholder="Ex. : plage de Aïn Diab",
            help="Repère libre enregistré avec l'analyse."
        )

        confidence = st.slider(
            "Seuil de confiance",
            0.05, 0.95, 0.25, 0.05,
            help="Score minimal pour conserver une détection. Une valeur basse "
                 "trouve plus d'objets mais ajoute des fausses détections."
        )

        imgsz = st.selectbox(
            "Taille d'inférence (px)",
            [640, 832, 1024],
            help="Une taille plus grande détecte mieux les petits objets, "
                 "mais l'analyse est plus lente."
        )

        run = st.button(
            "Lancer la détection",
            type="primary",
            disabled=uploaded is None,
            **ui.fit(st.button)
        )


# =========================================================
# RÉSULTATS
# =========================================================

with right:

    if uploaded is None:

        ui.empty_state(
            "Aucune image sélectionnée",
            "Importez une image à gauche pour lancer l'analyse.",
            "image"
        )

        st.stop()

    image = Image.open(uploaded).convert("RGB")
    signature = (uploaded.name, uploaded.size)

    if run:

        with st.spinner("Détection des déchets…"):

            annotated, detections = detector.predict(
                image, confidence, imgsz
            )

        stats = calculate_statistics(detections)

        record_analysis(
            uploaded.name, "Image", stats, detections,
            environment=environment, location=location
        )

        st.session_state.image_result = {
            "signature": signature,
            "annotated": annotated,
            "detections": detections,
            "stats": stats,
            "confidence": confidence,
        }

    result = st.session_state.get("image_result")

    if not result or result["signature"] != signature:

        with ui.panel("Aperçu", "Prête pour l'analyse."):
            st.image(image, **ui.fit(st.image))

        st.stop()

    stats = result["stats"]
    detections = result["detections"]

    # ---------- indicateurs ----------

    c1, c2, c3, c4 = st.columns(4, gap="small")

    with c1:
        ui.kpi("Détections", stats["total"], "Objets trouvés")

    with c2:
        ui.kpi(
            "Plastique", stats["plastic"], "Objets en plastique",
            color=class_color("plastic")
        )

    with c3:
        ui.kpi(
            "Part de plastique",
            f'{stats["plastic_ratio"]:.1f}%' if stats["total"] else "—",
            "Parmi toutes les détections"
        )

    with c4:
        ui.kpi(
            "Pollution plastique",
            stats["level"],
            f'Confiance moy. {stats["average_confidence"]:.0f}%' if stats["total"]
            else "Aucun objet détecté",
            color=level_color(stats["level"])
        )

    ui.gap(20)

    # ---------- image ----------

    tab_annotated, tab_original = st.tabs(["Annotée", "Originale"])

    with tab_annotated:

        st.image(result["annotated"], **ui.fit(st.image))

        buffer = io.BytesIO()
        Image.fromarray(result["annotated"]).save(buffer, format="PNG")

        st.download_button(
            "Télécharger l'image annotée",
            data=buffer.getvalue(),
            file_name="ecovision_image_annotee.png",
            mime="image/png",
            icon=":material/download:"
        )

    with tab_original:
        st.image(image, **ui.fit(st.image))

    ui.gap(20)

    # ---------- détails ----------

    if not detections:

        ui.empty_state(
            "Aucun déchet détecté",
            "Rien n'a été trouvé avec ce seuil de confiance. "
            "Essayez de l'abaisser puis relancez la détection.",
            "image"
        )

        st.stop()

    df = detections_to_dataframe(detections)

    d1, d2 = st.columns([1, 1.25], gap="medium")

    with d1:

        with ui.panel(
            "Détections par catégorie",
            "Objets trouvés dans cette image.",
            height=420
        ):
            charts.show(
                charts.category_chart(count_by_class(detections), height=310)
            )

    with d2:

        with ui.panel(
            "Détail des détections",
            "Les coordonnées des boîtes sont incluses dans le CSV.",
            height=420
        ):

            charts.detections_table(df)

            st.download_button(
                "Télécharger le CSV",
                data=df.to_csv(index=False).encode("utf-8-sig"),
                file_name="ecovision_detections.csv",
                mime="text/csv",
                icon=":material/download:"
            )
