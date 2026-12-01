"""Real-time analysis: live statistics, box drawing and the video processor."""

import threading
import time
from collections import deque

from modules.detector import MODEL_PATH, WasteDetector
from modules.render import draw_detections
from modules.statistics import calculate_statistics, is_plastic


# =========================================================
# LIVE STATISTICS (shared between the video thread and the page)
# =========================================================

class LiveStats:
    """Thread-safe counters updated frame after frame.
    """

    def __init__(self, history_size=150):

        self._lock = threading.Lock()
        self._started = time.time()

        self.frames = 0
        self.fps = 0.0
        self.latency_ms = 0.0

        self._current = {}
        self._tracks = {}
        self._untracked = []
        self._timeline = deque(maxlen=history_size)

    def update(self, detections, latency_ms):

        now = time.time()

        with self._lock:

            self.frames += 1
            self.latency_ms = (
                latency_ms if self.frames == 1
                else 0.8 * self.latency_ms + 0.2 * latency_ms
            )
            self.fps = 1000 / self.latency_ms if self.latency_ms else 0.0

            current = {}

            for d in detections:

                name = d["class_name"]
                current[name] = current.get(name, 0) + 1

                if d.get("track_id") is None:
                    self._untracked.append(
                        {"class_name": name, "confidence": d["confidence"]}
                    )
                else:
                    key = (name, d["track_id"])
                    self._tracks[key] = max(
                        self._tracks.get(key, 0.0), d["confidence"]
                    )

            self._current = current

            self._timeline.append({
                "t": round(now - self._started, 1),
                "objects": len(detections),
                "plastic": sum(
                    n for c, n in current.items() if is_plastic(c)
                ),
            })

    def unique_detections(self):

        tracked = [
            {"class_name": name, "confidence": conf}
            for (name, _), conf in self._tracks.items()
        ]

        return tracked + self._untracked

    def snapshot(self):

        with self._lock:

            detections = self.unique_detections()
            counts = {}

            for d in detections:
                counts[d["class_name"]] = counts.get(d["class_name"], 0) + 1

            return {
                "frames": self.frames,
                "fps": self.fps,
                "latency_ms": self.latency_ms,
                "duration": time.time() - self._started,
                "in_view": sum(self._current.values()),
                "current": dict(self._current),
                "counts": counts,
                "detections": detections,
                "stats": calculate_statistics(detections),
                "timeline": list(self._timeline),
            }


# =========================================================
# VIDEO PROCESSOR (browser camera through WebRTC)
# =========================================================

class LiveAnalyzer:
    """Detector + statistics for one live session, whatever the source."""

    def __init__(self, model_path=MODEL_PATH):

        self.detector = WasteDetector(model_path)
        self.stats = LiveStats()

        self.confidence = 0.25
        self.imgsz = 640
        self.frame_step = 2

        self._count = 0
        self._last = []

    def configure(self, confidence, imgsz, frame_step):

        self.confidence = confidence
        self.imgsz = imgsz
        self.frame_step = max(1, int(frame_step))

    def process(self, frame_bgr):
        """Analyze a frame (one out of `frame_step`) and return it annotated.
        """

        self._count += 1

        if self._count % self.frame_step == 0 or self._count == 1:

            start = time.perf_counter()

            self._last = self.detector.track(
                frame_bgr, self.confidence, self.imgsz
            )

            self.stats.update(
                self._last, (time.perf_counter() - start) * 1000
            )

        return draw_detections(frame_bgr, self._last)


try:
    from streamlit_webrtc import VideoProcessorBase
except ImportError:  # the page shows an install hint instead
    VideoProcessorBase = object


class WebRTCProcessor(VideoProcessorBase):

    def __init__(self):

        self.analyzer = LiveAnalyzer()

    @property
    def stats(self):
        return self.analyzer.stats

    def configure(self, confidence, imgsz, frame_step):
        self.analyzer.configure(confidence, imgsz, frame_step)

    def recv(self, frame):

        import av

        image = frame.to_ndarray(format="bgr24")

        return av.VideoFrame.from_ndarray(
            self.analyzer.process(image), format="bgr24"
        )
