"""Rapport de surveillance au format HTML ."""

from datetime import datetime
from html import escape

from modules.statistics import (
    WASTE_CLASSES,
    by_environment,
    class_totals,
    display_name,
    level_color,
    summarize_history,
)

STYLE = """
body{font-family:Inter,'Segoe UI',Arial,sans-serif;color:#18221D;max-width:900px;margin:32px auto;padding:0 24px;line-height:1.5}
h1{font-size:26px;margin:0 0 4px}h2{font-size:17px;margin:32px 0 10px;border-bottom:1px solid #E2E6E1;padding-bottom:6px}
.sub{color:#58665E;font-size:14px}
.kpis{display:flex;gap:12px;flex-wrap:wrap;margin-top:18px}
.kpi{flex:1;min-width:150px;border:1px solid #E2E6E1;border-radius:10px;padding:12px 14px}
.kpi b{display:block;font-size:24px}.kpi span{font-size:12px;color:#58665E}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;color:#58665E;font-size:11px;text-transform:uppercase;letter-spacing:.04em;border-bottom:1px solid #CDD4CE;padding:6px 8px 6px 0}
td{border-bottom:1px solid #E2E6E1;padding:7px 8px 7px 0}
.lvl{font-weight:600}
.note{font-size:12px;color:#58665E;margin-top:28px}
@media print{body{margin:0}}
"""


def _table(headers, rows):

    head = "".join(f"<th>{escape(h)}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows
    )

    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def build_report(history):
    """Retourne le rapport complet sous forme de page HTML."""

    summary = summarize_history(history)
    totals = class_totals(history)
    env = by_environment(history)

    kpis = [
        ("Analyses", len(history)),
        ("Détections", f"{summary['total']:,}"),
        ("Plastique", f"{summary['plastic']:,}"),
        ("Part de plastique", f"{summary['plastic_ratio']:.1f} %"),
    ]

    kpi_html = "".join(
        f'<div class="kpi"><b>{value}</b><span>{label}</span></div>'
        for label, value in kpis
    )

    category_rows = [
        (escape(display_name(name)), totals.get(name, 0))
        for name in WASTE_CLASSES
    ]

    env_rows = [
        (
            escape(r["environment"]),
            int(r["analyses"]),
            int(r["total"]),
            int(r["plastic"]),
            f"{r['plastic_ratio']:.1f} %",
        )
        for _, r in env.iterrows()
        if r["analyses"]
    ]

    analysis_rows = []

    for row in history:

        level = escape(str(row.get("level", "")))

        analysis_rows.append((
            escape(str(row.get("date", ""))),
            escape(str(row.get("source", ""))),
            escape(str(row.get("type", ""))),
            escape(str(row.get("environment", ""))),
            escape(str(row.get("location", "") or "—")),
            row.get("total", 0),
            row.get("plastic", 0),
            f'<span class="lvl" style="color:{level_color(level)}">{level}</span>',
        ))

    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>Rapport EcoVision AI</title><style>{STYLE}</style></head><body>
<h1>Rapport de surveillance de la pollution plastique</h1>
<div class="sub">EcoVision AI · généré le {datetime.now().strftime("%d/%m/%Y à %H:%M")}</div>
<div class="kpis">{kpi_html}</div>

<h2>Détections par catégorie</h2>
{_table(["Catégorie", "Détections"], category_rows)}

<h2>Synthèse par milieu</h2>
{_table(["Milieu", "Analyses", "Détections", "Plastique", "Part de plastique"], env_rows)}

<h2>Détail des analyses</h2>
{_table(["Date", "Source", "Type", "Milieu", "Lieu", "Détections", "Plastique", "Niveau"], analysis_rows)}

<p class="note">Le niveau de pollution est un indicateur indicatif fondé sur le nombre d'objets en
plastique détectés : aucun (0), faible (1-2), modéré (3-5), élevé (6-10), critique (plus de 10).
Pour les vidéos, les objets sont comptés une seule fois grâce au suivi lorsqu'il est disponible.</p>
</body></html>"""
