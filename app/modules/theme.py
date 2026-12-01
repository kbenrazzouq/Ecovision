"""Couleurs partagées par les graphiques et l'interface."""

ACCENT = "#1B6B50"
TEXT = "#18221D"
MUTED = "#58665E"
SUBTLE = "#8A968F"
BORDER = "#E2E6E1"
NEUTRAL = "#B7C2BB"

# Une couleur par catégorie de déchet. Le plastique est la catégorie mise en avant.
CLASS_COLORS = {
    "cardboard": "#A9805B",
    "clothes": "#7C6EA8",
    "glass": "#4A9BA6",
    "metal": "#6F7C88",
    "paper": "#C4A93F",
    "plastic": "#D2603A",
    "organic_waste": "#6C9A4E",
}


def class_color(name) -> str:
    key = str(name).strip().lower().replace(" ", "_")
    return CLASS_COLORS.get(key, SUBTLE)
