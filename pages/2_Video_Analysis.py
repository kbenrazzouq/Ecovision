import os
import subprocess
import tempfile
from pathlib import Path

import cv2
import streamlit as st

from modules import charts, ui
from modules.detector import MODEL_PATH, VideoAnalyzer, WasteDetector
from modules.statistics import (
    ENVIRONMENTS,
    calculate_statistics,
    count_by_class,
    level_color,
    record_analysis,
)
from modules.theme import class_color

ui.setup_page("Analyse vidéo")

ui.page_header(
    "Analyse vidéo",
    "Analysez une vidéo image par image pour détecter et compter les déchets "
    "visibles, sans compter plusieurs fois le même objet."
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


# =========================================================
# TRAITEMENT VIDÉO
# =========================================================

def make_browser_compatible(path: str) -> str:
    """Réencode la vidéo en H.264 pour qu'un navigateur puisse la lire.
    """

    try:
        import imageio_ffmpeg

        converted = str(Path(path).with_name(Path(path).stem + "_h264.mp4"))

        completed = subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", path,
                "-an", "-vcodec", "libx264", "-pix_fmt", "yuv420p",
                "-preset", "veryfast", "-crf", "23",
                "-movflags", "+faststart", converted,
            ],
            capture_output=True,
            timeout=600,
        )

        if (
            completed.returncode == 0
            and Path(converted).exists()
            and Path(converted).stat().st_size > 0
        ):
            Path(path).unlink(missing_ok=True)
            return converted

    except Exception:
        pass

    return path


def process_video(video_file, confidence, frame_step, progress):
    """Analyse la vidéo."""

    suffix = Path(video_file.name).suffix or ".mp4"

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(video_file.getbuffer())
        input_path = tmp.name

    handle, output_path = tempfile.mkstemp(prefix="ecovision_", suffix=".mp4")
    os.close(handle)

    cap = None
    writer = None

    try:

        cap = cv2.VideoCapture(input_path)

        if not cap.isOpened():
            raise RuntimeError("Impossible d'ouvrir cette vidéo.")

        fps = cap.get(cv2.CAP_PROP_FPS)

        if not fps or fps <= 0:
            fps = 25

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1

        writer = cv2.VideoWriter(
            output_path,
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps,
            (width, height)
        )

        if not writer.isOpened():
            raise RuntimeError("Impossible de créer la vidéo annotée.")

        analyzer = VideoAnalyzer(detector, confidence)

        analyzed_frames = 0
        frame_index = 0

        while True:

            ok, frame = cap.read()

            if not ok:
                break

            if frame_index % frame_step == 0:

                # OpenCV et YOLO travaillent tous deux en BGR : pas de conversion
                writer.write(analyzer.process(frame))
                analyzed_frames += 1

            else:

                writer.write(analyzer.overlay(frame))

            frame_index += 1

            if frame_index % 10 == 0:

                progress.progress(
                    min(frame_index / total_frames, 1.0),
                    text=f"Traitement de l'image {frame_index} sur {total_frames}"
                )

        cap.release()
        writer.release()
        cap = writer = None

        progress.progress(1.0, text="Préparation de la vidéo pour la lecture…")

        output_path = make_browser_compatible(output_path)

        detections = analyzer.counter.detections(
            min_frames=2 if analyzed_frames >= 4 else 1
        )

        return (
            output_path,
            detections,
            analyzed_frames,
            analyzer.tracking and analyzer.counter.uses_tracking,
        )

    finally:

        if cap is not None:
            cap.release()

        if writer is not None:
            writer.release()

        Path(input_path).unlink(missing_ok=True)


left, right = st.columns([1, 2.2], gap="large")


# =========================================================
# PARAMÈTRES
# =========================================================

with left:

    with ui.panel("Paramètres", "Choisissez une vidéo et réglez l'analyse."):

        video_file = st.file_uploader(
            "Vidéo",
            type=["mp4", "avi", "mov", "mkv"],
            label_visibility="collapsed"
        )

        environment = st.selectbox(
            "Milieu surveillé",
            ENVIRONMENTS,
            help="Permet de comparer la pollution entre les milieux."
        )

        location = st.text_input(
            "Lieu (facultatif)",
            placeholder="Ex. : berge de l'oued Tensift",
            help="Repère libre enregistré avec l'analyse."
        )

        confidence = st.slider(
            "Seuil de confiance",
            0.05, 0.95, 0.25, 0.05,
            help="Score minimal pour conserver une détection."
        )

        frame_step = st.slider(
            "Intervalle d'images",
            1, 15, 3,
            help="Analyse une image sur N. Une valeur élevée est plus rapide, "
                 "mais le suivi des objets est moins fiable."
        )

        run = st.button(
            "Analyser la vidéo",
            type="primary",
            disabled=video_file is None,
            **ui.fit(st.button)
        )


# =========================================================
# RÉSULTATS
# =========================================================

with right:

    if video_file is None:

        ui.empty_state(
            "Aucune vidéo sélectionnée",
            "Importez une vidéo à gauche pour lancer l'analyse.",
            "video"
        )

        st.stop()

    signature = (video_file.name, video_file.size)

    if run:

        previous = st.session_state.get("video_result")

        if previous:
            Path(previous["path"]).unlink(missing_ok=True)

        st.session_state.pop("video_result", None)

        progress = st.progress(0.0, text="Démarrage de l'analyse…")

        try:

            output_path, detections, analyzed, tracked = process_video(
                video_file, confidence, frame_step, progress
            )

        except Exception as error:

            progress.empty()
            st.error(f"L'analyse de la vidéo a échoué : {error}")
            st.stop()

        progress.empty()

        stats = calculate_statistics(detections)

        record_analysis(
            video_file.name, "Vidéo", stats, detections,
            environment=environment, location=location
        )

        st.session_state.video_result = {
            "signature": signature,
            "path": output_path,
            "stats": stats,
            "classes": count_by_class(detections),
            "frames": analyzed,
            "step": frame_step,
            "tracked": tracked,
        }

    result = st.session_state.get("video_result")

    if not result or result["signature"] != signature:

        with ui.panel("Aperçu", "Prête pour l'analyse."):
            st.video(video_file)

        st.stop()

    stats = result["stats"]

    # ---------- indicateurs ----------

    c1, c2, c3, c4 = st.columns(4, gap="small")

    with c1:
        ui.kpi("Objets distincts", stats["total"], "Dans toute la vidéo")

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
            f'{result["frames"]:,} images analysées',
            color=level_color(stats["level"])
        )

    ui.gap(16)

    if result["tracked"]:
        ui.note(
            "Chaque objet est suivi d'une image à l'autre : un déchet qui reste "
            "dans le champ n'est compté qu'une fois."
        )
    else:
        ui.note(
            "Le suivi des objets n'a pas pu être utilisé : pour chaque catégorie, "
            "on retient le plus grand nombre d'objets vus en même temps sur une "
            "image. Le total est donc une estimation basse."
        )

    ui.gap(12)

    # ---------- vidéo ----------

    tab_annotated, tab_original = st.tabs(["Annotée", "Originale"])

    with tab_annotated:

        st.video(result["path"])

        with open(result["path"], "rb") as f:
            video_bytes = f.read()

        st.download_button(
            "Télécharger la vidéo annotée",
            data=video_bytes,
            file_name="ecovision_video.mp4",
            mime="video/mp4",
            icon=":material/download:"
        )

    with tab_original:
        st.video(video_file)

    if stats["total"]:

        ui.gap(20)

        with ui.panel(
            "Objets par catégorie",
            "Objets distincts détectés dans la vidéo.",
            height=420
        ):
            charts.show(charts.category_chart(result["classes"], height=310))
