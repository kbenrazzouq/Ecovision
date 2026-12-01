"""Couche d'interface commune : thème, barre latérale et petits composants."""

import textwrap

import streamlit as st

from modules.statistics import load_history
from modules.theme import class_color


# =========================================================
# HELPERS
# =========================================================

def html(content: str):
    """Affiche du HTML sans que Markdown transforme les lignes indentées en bloc de code."""
    lines = textwrap.dedent(content).splitlines()
    cleaned = "\n".join(line.strip() for line in lines if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def fit(fn):
    """Largeur complète pour un élément Streamlit, selon la version."""
    if "stretch" in (fn.__doc__ or ""):
        return {"width": "stretch"}
    return {"use_container_width": True}


ICONS = {
    "image": '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/>'
             '<path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>',
    "video": '<path d="m16 13 5.223 3.482a.5.5 0 0 0 .777-.416V7.87a.5.5 0 0 0-.752-.432L16 10.5"/>'
             '<rect x="2" y="6" width="14" height="12" rx="2"/>',
    "chart": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/>'
             '<path d="M8 17v-3"/>',
    "alert": '<circle cx="12" cy="12" r="10"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
    "scan": '<path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/>'
            '<path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/>'
            '<circle cx="12" cy="12" r="3"/>',
}


def icon(name: str, size: int = 20, color: str = "currentColor") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'
    )


# =========================================================
# THEME
# =========================================================

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --bg: #F5F6F4;
    --surface: #FFFFFF;
    --border: #E2E6E1;
    --border-strong: #CDD4CE;
    --text: #18221D;
    --muted: #58665E;
    --subtle: #8A968F;
    --accent: #1B6B50;
    --accent-hover: #155540;
    --accent-soft: #E7F0EC;
}

/* ---------- Base ---------- */
.stApp {
    background: var(--bg);
    color: var(--text);
}

.stApp *:not([data-testid="stIconMaterial"]):not(code):not(pre):not([class*="material"]) {
    font-family: 'Inter', -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}

.stApp {
    -webkit-font-smoothing: antialiased;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stDecoration"],
[data-testid="stAppDeployButton"],
footer {
    display: none !important;
}

[data-testid="stHeaderActionElements"] {
    display: none !important;
}

.block-container {
    max-width: 1240px;
    padding: 2.5rem 2.5rem 4rem;
}

/* ---------- Page header ---------- */
.page-header {
    padding-bottom: 1.25rem;
    margin-bottom: 1.75rem;
    border-bottom: 1px solid var(--border);
}

.stApp h1.page-title {
    font-size: 1.75rem !important;
    font-weight: 600 !important;
    letter-spacing: -0.02em !important;
    line-height: 1.2 !important;
    color: var(--text) !important;
    margin: 0 !important;
    padding: 0 !important;
}

.stApp p.page-desc {
    margin: 0.5rem 0 0 0 !important;
    font-size: 0.95rem;
    line-height: 1.6;
    color: var(--muted) !important;
}

.section-title {
    font-size: 1rem;
    font-weight: 600;
    letter-spacing: -0.005em;
    color: var(--text);
    line-height: 1.3;
}

.section-desc {
    font-size: 0.8125rem;
    color: var(--muted);
    margin-top: 3px;
    line-height: 1.5;
}

.section-head {
    margin-bottom: 0.9rem;
}

.gap {
    width: 100%;
}

/* ---------- KPI cards ---------- */
.kpi {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px 20px 16px;
    height: 100%;
}

.kpi-label {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.8125rem;
    font-weight: 500;
    color: var(--muted);
}

.kpi-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    display: inline-block;
}

.kpi-value {
    font-size: 1.95rem;
    font-weight: 600;
    letter-spacing: -0.025em;
    line-height: 1.1;
    margin-top: 12px;
    color: var(--text);
    font-variant-numeric: tabular-nums;
}

.kpi-hint {
    font-size: 0.75rem;
    color: var(--subtle);
    margin-top: 6px;
}

/* ---------- Panels ---------- */
/* A panel is any vertical block that starts with a .panel-head element. */
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .panel-head) {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.1rem 1.25rem 1.25rem;
    box-sizing: border-box;
}

.panel-title {
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--text);
    line-height: 1.3;
}

.panel-desc {
    font-size: 0.8125rem;
    color: var(--muted);
    margin-top: 3px;
    line-height: 1.5;
}

.panel-head {
    margin-bottom: 0.75rem;
}

/* ---------- Key / value list ---------- */
.kv {
    margin-top: 0.35rem;
}

.kv-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    padding: 10px 0;
    border-top: 1px solid var(--border);
    font-size: 0.875rem;
}

.kv-key {
    color: var(--muted);
}

.kv-val {
    color: var(--text);
    font-weight: 500;
    text-align: right;
}

.stApp p.prose {
    font-size: 0.875rem !important;
    line-height: 1.65;
    color: var(--muted) !important;
    margin: 0 0 0.9rem 0;
}

.kv-val code {
    font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', monospace;
    font-size: 0.8125rem;
    background: #F1F4F1;
    color: var(--text);
    padding: 2px 7px;
    border-radius: 6px;
}

/* ---------- Pills & chips ---------- */
.pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 500;
    line-height: 1.6;
}

.pill::before {
    content: "";
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
}

.pill.ok { background: #E4F1EA; color: #17604A; }
.pill.warn { background: #FBF0DC; color: #8A5A00; }
.pill.error { background: #FBE7E4; color: #9C2F22; }

.chips {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.chip {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--surface);
    font-size: 0.8125rem;
    font-weight: 500;
    color: var(--text);
}

.chip i {
    width: 8px;
    height: 8px;
    border-radius: 2px;
    display: inline-block;
}

/* ---------- Empty state & note ---------- */
.empty {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    gap: 6px;
    padding: 56px 24px;
    border: 1px dashed var(--border-strong);
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.55);
}

.empty-icon {
    width: 44px;
    height: 44px;
    border-radius: 50%;
    background: var(--accent-soft);
    color: var(--accent);
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 8px;
}

.empty-title {
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--text);
}

.empty-text {
    font-size: 0.8125rem;
    color: var(--muted);
    max-width: 380px;
    line-height: 1.55;
}

.note {
    border-left: 3px solid var(--border-strong);
    padding: 2px 0 2px 12px;
    font-size: 0.8125rem;
    line-height: 1.55;
    color: var(--muted);
    margin: 0.25rem 0;
}

/* ---------- Info cards ---------- */
.info-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px 20px;
    height: 100%;
}

.info-title {
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--text);
}

.info-text {
    font-size: 0.8125rem;
    color: var(--muted);
    margin-top: 6px;
    line-height: 1.6;
}

/* ---------- Simple table ---------- */
table.simple {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.875rem;
}

table.simple,
table.simple th,
table.simple td {
    border: none;
    background: transparent;
}

table.simple th {
    text-align: left;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--subtle);
    padding: 0 12px 10px 0;
    border-bottom: 1px solid var(--border) !important;
}

table.simple td {
    padding: 12px 12px 12px 0;
    border-bottom: 1px solid var(--border) !important;
    color: var(--muted);
    vertical-align: top;
}

table.simple td:first-child {
    color: var(--text);
    font-weight: 500;
    white-space: nowrap;
}

table.simple tr:last-child td {
    border-bottom: none !important;
}

.muted {
    color: var(--subtle);
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background: var(--surface);
    border-right: 1px solid var(--border);
}

[data-testid="stSidebarNav"] {
    display: none !important;
}

.brand {
    display: flex;
    align-items: center;
    gap: 11px;
    padding: 4px 4px 4px;
}

.brand-mark {
    width: 34px;
    height: 34px;
    border-radius: 9px;
    background: var(--accent);
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.brand-name {
    font-size: 1rem;
    font-weight: 600;
    letter-spacing: -0.01em;
    color: var(--text);
    line-height: 1.15;
}

.brand-tag {
    font-size: 0.6875rem;
    color: var(--subtle);
    margin-top: 2px;
}

.nav-label {
    font-size: 0.6875rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--subtle);
    padding: 0 10px;
    margin: 4px 0 6px;
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
    border-radius: 8px;
    padding: 0.5rem 0.7rem;
    color: var(--muted);
    font-size: 0.875rem;
    font-weight: 500;
    transition: background 0.12s ease, color 0.12s ease;
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
    color: inherit !important;
    font-size: 0.875rem;
    font-weight: inherit;
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
    background: #F1F4F1;
    color: var(--text);
}

.side-card {
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 14px;
    background: #FAFBF9;
}

.side-card-label {
    font-size: 0.6875rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--subtle);
    margin-bottom: 8px;
}

.side-card-meta {
    font-size: 0.75rem;
    color: var(--muted);
    margin-top: 8px;
}

.side-foot {
    font-size: 0.6875rem;
    line-height: 1.7;
    color: var(--subtle);
    padding: 0 4px;
}

[data-testid="stSidebar"] hr {
    margin: 1rem 0;
}

/* ---------- Widgets ---------- */
.stButton > button,
.stDownloadButton > button {
    border-radius: 8px;
    font-weight: 500;
    font-size: 0.875rem;
    min-height: 2.5rem;
    border: 1px solid var(--border-strong);
    background: var(--surface);
    color: var(--text);
    box-shadow: none;
    transition: background 0.12s ease, border-color 0.12s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    border-color: var(--accent);
    color: var(--accent);
    background: var(--surface);
}

.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"] {
    background: var(--accent);
    border-color: var(--accent);
    color: #fff;
}

.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover {
    background: var(--accent-hover);
    border-color: var(--accent-hover);
    color: #fff;
}

.stButton > button:disabled {
    background: #ECEFEB;
    border-color: var(--border);
    color: var(--subtle);
}

[data-testid="stFileUploaderDropzone"] {
    background: #FAFBF9;
    border: 1px dashed var(--border-strong);
    border-radius: 10px;
}

[data-testid="stFileChip"] > div:first-child {
    background: var(--accent-soft) !important;
    color: var(--accent) !important;
}

[data-testid="stFileUploaderDropzone"]:hover {
    border-color: var(--accent);
}

[data-testid="stWidgetLabel"] p,
label p {
    font-size: 0.8125rem;
    font-weight: 500;
    color: var(--text) !important;
}

[data-baseweb="select"] > div,
[data-baseweb="input"] > div {
    border-radius: 8px;
    background: var(--surface);
    border-color: var(--border-strong);
}

[data-testid="stSlider"] [data-testid="stTickBarMin"],
[data-testid="stSlider"] [data-testid="stTickBarMax"] {
    color: var(--subtle);
    font-size: 0.75rem;
}

/* Tabs */
[data-baseweb="tab-list"] {
    gap: 4px;
    border-bottom: 1px solid var(--border);
}

[data-baseweb="tab"] {
    height: 2.5rem;
    padding: 0 0.9rem;
    font-size: 0.875rem;
    font-weight: 500;
    color: var(--muted);
}

[data-baseweb="tab"][aria-selected="true"] {
    color: var(--accent);
    font-weight: 600;
}

[data-baseweb="tab-highlight"] {
    background: var(--accent) !important;
    height: 2px;
}

[data-baseweb="tab-border"] {
    display: none;
}

/* Data, images, alerts, progress */
[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
}

[data-testid="stImage"] img,
[data-testid="stVideo"] video {
    border-radius: 10px;
}

[data-testid="stAlert"] {
    border-radius: 10px;
}

[data-testid="stProgress"] p {
    font-size: 0.8125rem;
    color: var(--muted) !important;
}

hr {
    border-color: var(--border);
}
</style>
"""


def _active_link_css(title: str) -> str:
    """Met en évidence le lien de la page courante dans la barre latérale."""

    for path, label, _ in NAV_ITEMS:

        if label != title:
            continue

        link = '[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]'

        if path == "app.py":
            selector = f'{link}[href=""], {link}[href="/"]'
        else:
            slug = path.split("/")[-1].removesuffix(".py").split("_", 1)[1]
            selector = f'{link}[href$="{slug}"]'

        return (
            f"<style>{selector} {{ background: #E7F0EC !important; "
            f"color: #1B6B50 !important; font-weight: 600 !important; }}</style>"
        )

    return ""


def apply_theme(title: str = ""):
    html(CSS + _active_link_css(title))


# =========================================================
# PAGE SETUP & SIDEBAR
# =========================================================

NAV_ITEMS = [
    ("app.py", "Tableau de bord", ":material/space_dashboard:"),
    ("pages/1_Image_Analysis.py", "Analyse d'image", ":material/image_search:"),
    ("pages/2_Video_Analysis.py", "Analyse vidéo", ":material/movie:"),
    ("pages/4_Live_Detection.py", "Détection en direct", ":material/videocam:"),
    ("pages/3_Environmental_Analytics.py", "Analyses environnementales", ":material/monitoring:"),
]


def setup_page(title: str):
    """Configuration commune, à appeler en premier sur chaque page."""

    try:
        st.set_page_config(
            page_title=f"{title} · EcoVision AI",
            page_icon=":material/eco:",
            layout="wide",
            initial_sidebar_state="expanded",
        )
    except Exception:
        st.set_page_config(
            page_title=f"{title} · EcoVision AI",
            layout="wide",
            initial_sidebar_state="expanded",
        )

    # L'historique est conservé sur disque : il survit au rechargement de la page.
    if "history" not in st.session_state:
        st.session_state.history = load_history()

    apply_theme(title)
    render_sidebar()


def render_sidebar():

    with st.sidebar:

        html(f"""
        <div class="brand">
            <div class="brand-mark">{icon("scan", 19, "#FFFFFF")}</div>
            <div>
                <div class="brand-name">EcoVision AI</div>
                <div class="brand-tag">Surveillance de la pollution plastique</div>
            </div>
        </div>
        """)

        gap(18)

        html('<div class="nav-label">Navigation</div>')

        for path, label, material_icon in NAV_ITEMS:
            st.page_link(path, label=label, icon=material_icon)

        gap(14)
        st.divider()

        html("""
        <div class="side-foot">
            EcoVision AI · Version 1.0<br>
        </div>
        """)


# =========================================================
# LAYOUT COMPONENTS
# =========================================================

def gap(height: int = 24):
    html(f'<div class="gap" style="height:{height}px"></div>')


def page_header(title: str, description: str = ""):
    html(f"""
    <div class="page-header">
        <h1 class="page-title">{title}</h1>
        <p class="page-desc">{description}</p>
    </div>
    """)


def section(title: str, description: str = ""):
    desc = f'<div class="section-desc">{description}</div>' if description else ""
    html(f"""
    <div class="section-head">
        <div class="section-title">{title}</div>
        {desc}
    </div>
    """)


def panel(title: str = "", description: str = "", height=None):
    """Une carte avec bordure : `with ui.panel("Titre"):`."""

    options = {"height": height} if height else {}
    container = st.container(border=False, **options)

    if title:
        desc = f'<div class="panel-desc">{description}</div>' if description else ""
        with container:
            html(f"""
            <div class="panel-head">
                <div class="panel-title">{title}</div>
                {desc}
            </div>
            """)

    return container


def kpi(label: str, value, hint: str = "", color: str = ""):
    dot = f'<span class="kpi-dot" style="background:{color}"></span>' if color else ""
    html(f"""
    <div class="kpi">
        <div class="kpi-label">{dot}{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-hint">{hint}</div>
    </div>
    """)


def pill(text: str, kind: str = "ok") -> str:
    return f'<span class="pill {kind}">{text}</span>'


def key_values(rows):
    """rows: list of (label, value-as-html)."""
    body = "".join(
        f'<div class="kv-row"><span class="kv-key">{k}</span>'
        f'<span class="kv-val">{v}</span></div>'
        for k, v in rows
    )
    html(f'<div class="kv">{body}</div>')


def chips(names):
    body = "".join(
        f'<span class="chip"><i style="background:{class_color(n)}"></i>{label}</span>'
        for n, label in names
    )
    html(f'<div class="chips">{body}</div>')


def empty_state(title: str, text: str = "", icon_name: str = "chart", height: int = 0):
    min_height = f' style="min-height:{height}px"' if height else ""
    html(f"""
    <div class="empty"{min_height}>
        <div class="empty-icon">{icon(icon_name, 20)}</div>
        <div class="empty-title">{title}</div>
        <div class="empty-text">{text}</div>
    </div>
    """)


def note(text: str):
    html(f'<div class="note">{text}</div>')


def simple_table(headers, rows):
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>"
        for row in rows
    )
    html(f'<table class="simple"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')
