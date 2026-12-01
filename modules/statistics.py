"""Statistiques, indicateurs de pollution et historique des analyses."""

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
HISTORY_FILE = ROOT_DIR / "results" / "history.json"

# Les classes apprises par le modèle
WASTE_CLASSES = [
    "Cardboard",
    "Clothes",
    "Glass",
    "Metal",
    "Paper",
    "Plastic",
    "organic_waste",
]

# Seule la classe Plastic est considérée comme du plastique
PLASTIC_CLASSES = ["plastic"]

CLASS_LABELS = {
    "cardboard": "Carton",
    "clothes": "Vêtements",
    "glass": "Verre",
    "metal": "Métal",
    "paper": "Papier",
    "plastic": "Plastique",
    "organic_waste": "Déchets organiques",
}

# Milieux surveillés
ENVIRONMENTS = ["Urbain", "Plage", "Rivière", "Autre"]

ENVIRONMENT_DESCRIPTIONS = {
    "Urbain": "Rues, trottoirs et espaces publics.",
    "Plage": "Littoral, sable et laisses de mer.",
    "Rivière": "Berges et abords des cours d'eau.",
    "Autre": "Tout autre milieu surveillé.",
}

# Niveau de pollution plastique d'une analyse :
POLLUTION_LEVELS = [
    (0, "Aucune", "#1B6B50"),
    (2, "Faible", "#6C9A4E"),
    (5, "Modérée", "#D9A21B"),
    (10, "Élevée", "#D2603A"),
    (None, "Critique", "#B3261E"),
]

HISTORY_COLUMNS = [
    "date", "source", "type", "environment", "location",
    "total", "plastic", "plastic_ratio", "level", "average_confidence",
]


# ---------------------------------------------------------
# Noms de classes
# ---------------------------------------------------------

def _key(class_name):
    return str(class_name).strip().lower().replace(" ", "_")


def canonical_name(class_name):
    key = _key(class_name)
    for name in WASTE_CLASSES:
        if _key(name) == key:
            return name
    return str(class_name)


def display_name(class_name):
    key = _key(class_name)
    return CLASS_LABELS.get(key, key.replace("_", " ").capitalize())


def is_plastic(class_name):
    return _key(class_name) in PLASTIC_CLASSES


def pollution_level(plastic_count):
    for limit, label, color in POLLUTION_LEVELS:
        if limit is None or plastic_count <= limit:
            return label, color
    return POLLUTION_LEVELS[-1][1:]


def level_color(label):
    for _, name, color in POLLUTION_LEVELS:
        if name == label:
            return color
    return "#8A968F"


# ---------------------------------------------------------
# Statistiques d'une analyse
# ---------------------------------------------------------

def detections_to_dataframe(detections):

    columns = [
        "class_id", "class_name", "confidence",
        "x1", "y1", "x2", "y2",
    ]

    return pd.DataFrame(detections, columns=columns)


def count_by_class(detections):
    """Nombre de détections par classe """

    counts = {}

    for d in detections:
        name = canonical_name(d["class_name"])
        counts[name] = counts.get(name, 0) + 1

    return counts


def calculate_statistics(detections):

    total = len(detections)

    plastic = sum(is_plastic(d["class_name"]) for d in detections)

    return {
        "total": total,
        "plastic": plastic,
        "plastic_ratio": plastic / total * 100 if total else 0,
        "average_confidence": (
            sum(d["confidence"] for d in detections) / total * 100
            if total else 0
        ),
        "level": pollution_level(plastic)[0],
    }


# ---------------------------------------------------------
# Historique (conservé sur disque)
# ---------------------------------------------------------

def load_history():

    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def save_history(history):

    try:
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        HISTORY_FILE.write_text(
            json.dumps(history, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
    except OSError:
        pass


def clear_history():

    st.session_state.history = []
    save_history([])


def record_analysis(source, kind, stats, detections,
                    environment="Autre", location=""):
    """Enregistre une analyse dans l'historique """

    st.session_state.setdefault("history", [])

    st.session_state.history.append({
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source": source,
        "type": kind,
        "environment": environment,
        "location": location.strip(),
        **stats,
        "classes": count_by_class(detections),
    })

    save_history(st.session_state.history)


# ---------------------------------------------------------
# Agrégations sur l'historique
# ---------------------------------------------------------

def class_totals(history):
    """Total cumulé par catégorie sur toutes les analyses."""

    totals = Counter()

    for row in history:
        totals.update(row.get("classes", {}))

    return dict(totals)


def summarize_history(history):

    total = sum(row.get("total", 0) for row in history)
    plastic = sum(row.get("plastic", 0) for row in history)

    # Confiance moyenne pondérée par le nombre de détections
    weighted = sum(
        row.get("average_confidence", 0) * row.get("total", 0)
        for row in history
    )

    return {
        "total": total,
        "plastic": plastic,
        "plastic_ratio": plastic / total * 100 if total else 0,
        "average_confidence": weighted / total if total else 0,
    }


def by_environment(history):

    rows = {name: {"analyses": 0, "total": 0, "plastic": 0}
            for name in ENVIRONMENTS}

    for row in history:
        env = row.get("environment") or "Autre"
        entry = rows.setdefault(env, {"analyses": 0, "total": 0, "plastic": 0})
        entry["analyses"] += 1
        entry["total"] += row.get("total", 0)
        entry["plastic"] += row.get("plastic", 0)

    df = pd.DataFrame(
        [{"environment": name, **values} for name, values in rows.items()]
    )

    df["plastic_ratio"] = df.apply(
        lambda r: r["plastic"] / r["total"] * 100 if r["total"] else 0, axis=1
    )

    return df


def history_dataframe(history):
    """Historique sous forme de tableau, avec toutes les colonnes attendues."""

    df = pd.DataFrame(history)

    for column in HISTORY_COLUMNS:
        if column not in df.columns:
            df[column] = None

    return df[HISTORY_COLUMNS]


def export_dataframe(history):
    """Historique prêt à exporter en CSV."""

    df = history_dataframe(history)

    for name in WASTE_CLASSES:
        df[display_name(name)] = [
            row.get("classes", {}).get(name, 0) for row in history
        ]

    return df.rename(columns={
        "date": "Date",
        "source": "Source",
        "type": "Type",
        "environment": "Milieu",
        "location": "Lieu",
        "total": "Détections",
        "plastic": "Plastique",
        "plastic_ratio": "Part de plastique (%)",
        "level": "Niveau de pollution",
        "average_confidence": "Confiance moyenne (%)",
    })
