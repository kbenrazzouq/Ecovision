"""Détection des déchets avec YOLO, pour les images et les vidéos."""

from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from ultralytics import YOLO

from modules.statistics import canonical_name

ROOT_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT_DIR / "models" / "best.pt"


def extract_detections(result):
    """Liste des détections d'un résultat YOLO (classe, confiance, boîte)."""

    detections = []

    if result.boxes is None:
        return detections

    names = result.names

    for box in result.boxes:

        class_id = int(box.cls[0].item())
        x1, y1, x2, y2 = (float(v) for v in box.xyxy[0].tolist())

        detections.append({
            "class_id": class_id,
            "class_name": canonical_name(names[class_id]),
            "confidence": round(float(box.conf[0].item()), 4),
            "x1": round(x1, 1),
            "y1": round(y1, 1),
            "x2": round(x2, 1),
            "y2": round(y2, 1),
        })

    return detections


class WasteDetector:

    def __init__(self, model_path=MODEL_PATH):

        self.model_path = Path(model_path)

        if not self.model_path.exists():
            raise FileNotFoundError(f"Modèle introuvable : {self.model_path}")

        self.model = YOLO(str(self.model_path))

    def new_model(self):
        """Nouvelle instance du modèle"""
        return YOLO(str(self.model_path))

    @staticmethod
    def _to_bgr(image):
        """YOLO attend des images BGR (format OpenCV) lorsqu'on lui passe un tableau numpy."""

        if isinstance(image, Image.Image):
            image = np.array(image.convert("RGB"))[:, :, ::-1]

        return np.ascontiguousarray(image)

    def predict(self, image, confidence=0.25, imgsz=640):
        """Retourne (image annotée en RGB, liste des détections)."""

        results = self.model.predict(
            source=self._to_bgr(image),
            conf=confidence,
            imgsz=imgsz,
            verbose=False,
        )

        result = results[0]

        annotated_rgb = np.ascontiguousarray(result.plot()[:, :, ::-1])

        return annotated_rgb, extract_detections(result)


# =========================================================
# VIDÉO : comptage d'objets distincts
# =========================================================

class ObjectCounter:
    """Compte les objets distincts d'une vidéo.

    Avec le suivi (ByteTrack), un objet qui reste à l'écran n'est compté qu'une
    seule fois.
    """

    def __init__(self):

        self.tracks = {}
        self.frame_max = Counter()
        self.conf_sum = Counter()
        self.conf_n = Counter()
        self.class_ids = {}

    def update(self, result):

        boxes = result.boxes

        if boxes is None or len(boxes) == 0:
            return

        ids = boxes.id
        in_frame = Counter()

        for i, box in enumerate(boxes):

            class_id = int(box.cls[0].item())
            name = canonical_name(result.names[class_id])
            conf = float(box.conf[0].item())

            self.class_ids[name] = class_id
            in_frame[name] += 1
            self.conf_sum[name] += conf
            self.conf_n[name] += 1

            if ids is not None:

                track = self.tracks.setdefault(
                    int(ids[i].item()),
                    {"classes": Counter(), "conf": []},
                )
                track["classes"][name] += 1
                track["conf"].append(conf)

        for name, count in in_frame.items():
            self.frame_max[name] = max(self.frame_max[name], count)

    @property
    def uses_tracking(self):
        return bool(self.tracks)

    def detections(self, min_frames=2):
        """Un élément par objet distinct """

        out = []

        if self.tracks:

            kept = [t for t in self.tracks.values() if len(t["conf"]) >= min_frames]

            for track in kept or self.tracks.values():

                name = track["classes"].most_common(1)[0][0]

                out.append({
                    "class_id": self.class_ids.get(name, -1),
                    "class_name": name,
                    "confidence": sum(track["conf"]) / len(track["conf"]),
                })

            return out

        for name, count in self.frame_max.items():

            average = self.conf_sum[name] / self.conf_n[name]

            out.extend(
                {
                    "class_id": self.class_ids.get(name, -1),
                    "class_name": name,
                    "confidence": average,
                }
                for _ in range(count)
            )

        return out


class VideoAnalyzer:
    """Analyse une vidéo image par image avec suivi des objets."""

    def __init__(self, detector, confidence=0.25, imgsz=640):

        self.detector = detector
        self.confidence = confidence
        self.imgsz = imgsz

        # Instance dédiée : le suivi ne doit pas perturber l'analyse d'images
        self.model = detector.new_model()
        self.tracking = True
        self.counter = ObjectCounter()
        self.last = None

    def process(self, frame_bgr):
        """Analyse une image BGR et retourne l'image annotée (BGR)."""

        result = None

        if self.tracking:
            try:
                result = self.model.track(
                    frame_bgr,
                    conf=self.confidence,
                    imgsz=self.imgsz,
                    persist=True,
                    tracker="bytetrack.yaml",
                    verbose=False,
                )[0]
            except Exception:
                # Suivi indisponible : on repart sur une instance propre
                self.tracking = False
                self.model = self.detector.new_model()

        if result is None:
            result = self.model.predict(
                frame_bgr,
                conf=self.confidence,
                imgsz=self.imgsz,
                verbose=False,
            )[0]

        self.counter.update(result)
        self.last = result

        return result.plot()

    def overlay(self, frame_bgr):
        """Image non analysée : on réaffiche les dernières détections dessus."""

        if self.last is None:
            return frame_bgr

        try:
            return self.last.plot(img=frame_bgr.copy())
        except Exception:
            return frame_bgr
