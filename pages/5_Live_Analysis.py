import time

import cv2
import streamlit as st

from modules import charts, ui
from modules.detector import MODEL_PATH
from modules.live import LiveAnalyzer
from modules.statistics import record_analysis
from modules.theme import class_color

ui.setup_page("Live analysis")

ui.page_header(
    "Live analysis",
    "Detect and count visible waste in real time from a camera or a video stream."
)

if not MODEL_PATH.exists():

    ui.empty_state(
        "Model not found",
        "Copy the trained weights (best.pt) into the models/ folder, "
        "then reload this page.",
        "alert"
    )

    st.stop()

try:
    from streamlit_webrtc import WebRtcMode, webrtc_streamer
    from modules.live import WebRTCProcessor
except ImportError:
    WebRtcMode = webrtc_streamer = WebRTCProcessor = None


# =========================================================
# LIVE DISPLAY
# =========================================================

def render(snapshot, slots):
    """Fill the KPI cards and charts with the latest numbers."""

    stats = snapshot["stats"]

    with slots["kpis"].container():

        c1, c2, c3, c4 = st.columns(4, gap="small")

        with c1:
            ui.kpi("In view", snapshot["in_view"], "Objects right now")

        with c2:
            ui.kpi("Unique objects", stats["total"], "Counted once each")

        with c3:
            ui.kpi(
                "Plastic", stats["plastic"], "Unique plastic objects",
                color=class_color("plastic")
            )

        with c4:
            ui.kpi(
                "Speed", f'{snapshot["fps"]:.1f} fps',
                f'{snapshot["latency_ms"]:.0f} ms per analysis'
            )

    with slots["charts"].container():

        d1, d2 = st.columns([1, 1.25], gap="medium")

        with d1:
            with ui.panel(
                "Objects by category",
                "Distinct objects since the start.",
                height=380
            ):
                charts.show(
                    charts.category_chart(snapshot["counts"], height=280),
                    key="live_category_chart",
                )

        with d2:
            with ui.panel(
                "Activity",
                "Objects in view over the last moments.",
                height=380
            ):
                if snapshot["timeline"]:
                    charts.show(
                        charts.live_timeline(snapshot["timeline"], height=280),
                        key="live_timeline_chart",
                    )


def save_pending_session():
    """Add the session that just ended to the history (once)."""

    pending = st.session_state.pop("live_pending", None)

    if not pending or pending["stats"]["total"] == 0:
        return

    record_analysis(
        pending["source"], "Live", pending["stats"], pending["detections"]
    )

    st.session_state.live_saved = pending


# =========================================================
# LAYOUT
# =========================================================

left, right = st.columns([1, 2.2], gap="large")

with left:

    with ui.panel("Input", "Choose a source and adjust the settings."):

        source = st.radio(
            "Source",
            ["Browser camera", "Stream or IP camera"],
            label_visibility="collapsed"
        )

        stream_url = ""

        if source == "Stream or IP camera":

            stream_url = st.text_input(
                "Address",
                placeholder="rtsp://…  http://…/video  or 0 for a local webcam",
                help="RTSP, HTTP or file address. Enter 0 to use the webcam "
                     "of the computer running the app."
            )

        confidence = st.slider(
            "Confidence threshold",
            0.05, 0.95, 0.35, 0.05,
            help="Minimum score required to keep a detection."
        )

        imgsz = st.selectbox(
            "Inference size (px)",
            [320, 480, 640],
            index=2,
            help="Smaller sizes are faster, larger ones detect smaller objects."
        )

        frame_step = st.slider(
            "Frame interval",
            1, 6, 2,
            help="Analyze one frame out of N. Higher values give a smoother "
                 "video on slower computers."
        )

with right:

    slots = {
        "kpis": st.empty(),
        "charts": st.empty(),
    }

    # ---------------------------------------------------------
    # Browser camera (WebRTC)
    # ---------------------------------------------------------
    if source == "Browser camera":

        if webrtc_streamer is None:

            ui.empty_state(
                "Component missing",
                "Install it with: pip install streamlit-webrtc av",
                "alert"
            )

            st.stop()

        context = webrtc_streamer(
            key="ecovision-live",
            mode=WebRtcMode.SENDRECV,
            video_processor_factory=WebRTCProcessor,
            rtc_configuration={
                "iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]
            },
            media_stream_constraints={
                "video": {"width": {"ideal": 640}, "frameRate": {"ideal": 24}},
                "audio": False,
            },
            async_processing=True,
        )

        ui.note(
            "Your browser asks for permission to use the camera. "
            "Outside localhost, the app must be served over HTTPS."
        )

        if not context.state.playing:
            # Only a stopped stream is saved: moving a slider while it
            # plays reruns the script and must not duplicate the session.
            save_pending_session()

        if context.state.playing:

            while context.state.playing:

                processor = context.video_processor

                if processor is not None:

                    processor.configure(confidence, imgsz, frame_step)

                    snapshot = processor.stats.snapshot()
                    snapshot["source"] = "Browser camera"

                    if snapshot["frames"]:
                        st.session_state.live_pending = {
                            "source": "Browser camera",
                            "stats": snapshot["stats"],
                            "detections": snapshot["detections"],
                        }
                        st.session_state.live_last = snapshot
                        render(snapshot, slots)

                time.sleep(0.4)

        elif st.session_state.get("live_last"):

            render(st.session_state.live_last, slots)

    # ---------------------------------------------------------
    # Stream / IP camera / local webcam (OpenCV)
    # ---------------------------------------------------------
    else:

        save_pending_session()

        start = st.button(
            "Start analysis",
            type="primary",
            disabled=not stream_url.strip(),
            **ui.fit(st.button)
        )

        stop_hint = st.empty()
        frame_slot = st.empty()

        if start:

            address = stream_url.strip()
            capture = cv2.VideoCapture(int(address) if address.isdigit() else address)

            if not capture.isOpened():

                st.error("This source could not be opened. Check the address.")
                st.stop()

            analyzer = LiveAnalyzer()
            analyzer.configure(confidence, imgsz, frame_step)

            stop_hint.caption("Analysis running. Press Stop or change a setting to end it.")
            st.button("Stop", **ui.fit(st.button))

            last_render = 0.0

            try:

                while True:

                    ok, frame = capture.read()

                    if not ok:
                        st.warning("The stream ended or was interrupted.")
                        break

                    annotated = analyzer.process(frame)

                    frame_slot.image(
                        cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB),
                        **ui.fit(st.image)
                    )

                    if time.time() - last_render > 0.5:

                        last_render = time.time()

                        snapshot = analyzer.stats.snapshot()

                        st.session_state.live_pending = {
                            "source": address,
                            "stats": snapshot["stats"],
                            "detections": snapshot["detections"],
                        }
                        st.session_state.live_last = snapshot

                        render(snapshot, slots)

            finally:
                capture.release()

        elif st.session_state.get("live_last"):

            render(st.session_state.live_last, slots)

        else:

            ui.empty_state(
                "No stream running",
                "Enter the address of a stream or camera, then start the analysis.",
                "video"
            )

    if st.session_state.get("live_saved"):

        saved = st.session_state.live_saved

        ui.note(
            f'Last session saved to the dashboard: {saved["stats"]["total"]} '
            f'unique objects, {saved["stats"]["plastic"]} plastic.'
        )
