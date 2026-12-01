import threading
import time

import streamlit as st

from modules import ui
from modules.detector import MODEL_PATH, VideoAnalyzer, WasteDetector
from modules.statistics import (
    ENVIRONMENTS,
    calculate_statistics,
    level_color,
    record_analysis,
)
from modules.theme import class_color

ui.setup_page("Détection en direct")

ui.page_header(
    "Détection en direct",
    "Détectez et comptez les déchets en temps réel avec la caméra de votre appareil."
)

try:
    import av
    from streamlit_webrtc import WebRtcMode, webrtc_streamer
except ImportError:

    ui.empty_state(
        "Module manquant",
        "Installez la détection en direct avec la commande : "
        "pip install streamlit-webrtc av, puis rechargez la page.",
        "alert"
    )

    st.stop()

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


# =========================================================
# TRAITEMENT DU FLUX VIDÉO (thread séparé)
# =========================================================

class LiveProcessor:
    """Applique le modèle à chaque image de la caméra et compte les objets distincts."""

    def __init__(self):

        self.lock = threading.Lock()
        self.analyzer = VideoAnalyzer(detector, 0.25, 640)
        self.confidence = 0.25
        self.step = 2
        self.frames = 0
        self.analyzed = 0

    def recv(self, frame):

        image = frame.to_ndarray(format="bgr24")

        with self.lock:

            self.analyzer.confidence = self.confidence

            if self.frames % self.step == 0:
                output = self.analyzer.process(image)
                self.analyzed += 1
            else:
                output = self.analyzer.overlay(image)

            self.frames += 1

        return av.VideoFrame.from_ndarray(output, format="bgr24")

    def snapshot(self):
        """Détections distinctes comptées jusqu'ici."""

        with self.lock:

            detections = self.analyzer.counter.detections(
                min_frames=2 if self.analyzed >= 4 else 1
            )

            return detections, self.analyzed


def show_indicators(stats, analyzed):

    c1, c2, c3, c4 = st.columns(4, gap="small")

    with c1:
        ui.kpi("Objets distincts", stats["total"], "Depuis le début du direct")

    with c2:
        ui.kpi(
            "Plastique", stats["plastic"], "Objets en plastique",
            color=class_color("plastic")
        )

    with c3:
        ui.kpi(
            "Part de plastique",
            f'{stats["plastic_ratio"]:.1f}%' if stats["total"] else "—",
            "Parmi tous les objets"
        )

    with c4:
        ui.kpi(
            "Pollution plastique",
            stats["level"],
            f"{analyzed:,} images analysées",
            color=level_color(stats["level"])
        )


left, right = st.columns([1, 2.2], gap="large")


# =========================================================
# PARAMÈTRES
# =========================================================

with left:

    with ui.panel("Paramètres", "Réglez la détection pendant le direct."):

        environment = st.selectbox("Milieu surveillé", ENVIRONMENTS)

        location = st.text_input(
            "Lieu (facultatif)",
            placeholder="Ex. : plage de Aïn Diab"
        )

        confidence = st.slider(
            "Seuil de confiance",
            0.05, 0.95, 0.25, 0.05,
            help="Score minimal pour conserver une détection."
        )

        step = st.slider(
            "Intervalle d'images",
            1, 10, 2,
            help="Analyse une image sur N. Augmentez-le si le direct "
                 "est saccadé (ordinateur sans carte graphique)."
        )

        ui.note(
            "Cliquez sur « START » puis autorisez l'accès à la caméra. "
            "Cliquez sur « STOP » pour terminer, puis enregistrez la session."
        )


# =========================================================
# DIRECT
# =========================================================

with right:

    ctx = webrtc_streamer(
        key="ecovision-live",
        mode=WebRtcMode.SENDRECV,
        video_processor_factory=LiveProcessor,
        media_stream_constraints={"video": {"width": {"ideal": 640}}, "audio": False},
        rtc_configuration={
            "iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]
        },
        async_processing=True,
    )

    ui.gap(12)

    live_area = st.empty()

    if ctx.state.playing:

        while ctx.state.playing:

            processor = ctx.video_processor

            if processor is not None:

                processor.confidence = confidence
                processor.step = step

                detections, analyzed = processor.snapshot()
                stats = calculate_statistics(detections)

                st.session_state.live_snapshot = {
                    "stats": stats,
                    "detections": detections,
                    "analyzed": analyzed,
                    "saved": False,
                }

                with live_area.container():
                    show_indicators(stats, analyzed)

            time.sleep(0.5)

    snapshot = st.session_state.get("live_snapshot")

    if not ctx.state.playing and snapshot and snapshot["stats"]["total"] >= 0:

        with live_area.container():

            ui.section("Dernière session", "Résultat du dernier direct terminé.")
            show_indicators(snapshot["stats"], snapshot["analyzed"])

            ui.gap(12)

            if snapshot["saved"]:
                ui.note("Session enregistrée dans l'historique.")

            elif snapshot["analyzed"] and st.button(
                "Enregistrer la session",
                type="primary",
                icon=":material/save:"
            ):

                record_analysis(
                    f"Direct {time.strftime('%H:%M')}",
                    "Direct",
                    snapshot["stats"],
                    snapshot["detections"],
                    environment=environment,
                    location=location,
                )

                snapshot["saved"] = True
                st.rerun()

    elif not ctx.state.playing:

        ui.empty_state(
            "Direct arrêté",
            "Démarrez la caméra pour détecter les déchets en temps réel.",
            "video"
        )
