"""Box drawing shared by the pages: same colours as the charts, readable at any resolution."""

import cv2
import numpy as np

from modules.statistics import display_name
from modules.theme import class_color


def _bgr(hex_color: str):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (4, 2, 0))


def draw_detections(frame_bgr, detections):
    """Draw boxes and labels on a BGR frame (in place) and return it.
    """

    if not detections:
        return frame_bgr

    height, width = frame_bgr.shape[:2]
    scale = max(height, width) / 960.0

    line = max(2, int(round(2 * scale)))
    font_scale = max(0.5, 0.5 * scale)
    font_line = max(1, int(round(scale)))

    for d in detections:

        color = _bgr(class_color(d["class_name"]))

        p1 = (int(d["x1"]), int(d["y1"]))
        p2 = (int(d["x2"]), int(d["y2"]))

        cv2.rectangle(frame_bgr, p1, p2, color, line)

        label = f'{display_name(d["class_name"])} {d["confidence"]:.0%}'

        (w, h), base = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_line
        )

        pad = max(3, int(3 * scale))
        top = max(p1[1] - h - base - 2 * pad, 0)

        cv2.rectangle(
            frame_bgr,
            (p1[0], top),
            (p1[0] + w + 2 * pad, top + h + base + 2 * pad),
            color, -1
        )
        cv2.putText(
            frame_bgr, label, (p1[0] + pad, top + h + pad),
            cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255),
            font_line, cv2.LINE_AA
        )

    return frame_bgr


def annotate_rgb(image_rgb, detections):

    bgr = np.ascontiguousarray(np.asarray(image_rgb)[:, :, ::-1]).copy()

    return np.ascontiguousarray(draw_detections(bgr, detections)[:, :, ::-1])
