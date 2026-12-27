"""Costruzione della email HTML minimale: sezioni, riassunti e testi nella lingua configurata."""

from __future__ import annotations

import html as html_lib

from . import config, i18n
from .curation import CuratedItem

_STYLE = (
    "font-family:Arial,Helvetica,sans-serif;color:#1a1a1a;max-width:720px;margin:0 auto;padding:16px;"
)


def build_subject(date_label: str) -> str:
    return f"GiornaleTech — {i18n.tagline(config.LANGUAGE)} — {date_label}"


def _language_notice() -> str:
    """Avviso in inglese quando il valore LANGUAGE del .env non è supportato."""
    raw = html_lib.escape(config.LANGUAGE_RAW)
    return (
        '<p style="color:#b00020;font-size:13px;margin-top:8px;">'
        f"Notice: language &quot;{raw}&quot; not found — digest generated in English."
        "</p>"
    )


def build_html(curated: list[CuratedItem], date_label: str) -> str:
    groups: dict[str, list[CuratedItem]] = {section: [] for section in i18n.SECTION_ORDER}
    for item in curated:
        groups.setdefault(item.section, []).append(item)

    parts: list[str] = [
        f'<div style="{_STYLE}">',
        f'<h1 style="font-size:22px;border-bottom:2px solid #1a1a1a;padding-bottom:8px;">'
        f"GiornaleTech — {html_lib.escape(date_label)}</h1>",
    ]
    if config.LANGUAGE_FALLBACK:
        parts.append(_language_notice())

    for section in i18n.SECTION_ORDER:
        items = groups.get(section)
        if not items:
            continue
        emoji = i18n.SECTION_EMOJI.get(section, "📰")
        # quote=False: nei nodi di testo l'apostrofo dei nomi di sezione
        # (es. "Modèles d'IA") non va convertito in entità
        display = html_lib.escape(i18n.section_display(config.LANGUAGE, section), quote=False)
        parts.append(f'<h2 style="font-size:17px;margin-top:24px;">{emoji} {display}</h2>')
        parts.append('<ul style="padding-left:20px;">')
        for item in items:
            title = html_lib.escape(item.title)
            url = html_lib.escape(item.url, quote=True)
            summary = html_lib.escape(item.summary)
            parts.append(
                f'<li style="margin-bottom:12px;"><a href="{url}" style="color:#0b57d0;font-weight:bold;">{title}</a>'
                + (f'<div style="color:#444;font-size:14px;">{summary}</div>' if summary else "")
                + "</li>"
            )
        parts.append("</ul>")

    parts.append(f'<p style="color:#888;font-size:12px;margin-top:32px;">{html_lib.escape(i18n.footer(config.LANGUAGE))}</p>')
    parts.append("</div>")
    return "\n".join(parts)
