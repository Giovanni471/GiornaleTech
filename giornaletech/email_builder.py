"""Costruzione della email HTML minimale, con sezioni e riassunti in italiano."""

from __future__ import annotations

import html as html_lib

from .curation import CuratedItem, SECTION_ORDER

_SECTION_EMOJI = {
    "Modelli AI": "🤖",
    "Repo & Software": "📦",
    "Tech & Ricerca": "🔧",
    "Altro": "📰",
}

_STYLE = (
    "font-family:Arial,Helvetica,sans-serif;color:#1a1a1a;max-width:720px;margin:0 auto;padding:16px;"
)


def build_subject(date_label: str) -> str:
    return f"GiornaleTech — {date_label}"


def build_html(curated: list[CuratedItem], date_label: str) -> str:
    groups: dict[str, list[CuratedItem]] = {section: [] for section in SECTION_ORDER}
    for item in curated:
        groups.setdefault(item.section, []).append(item)

    parts: list[str] = [
        f'<div style="{_STYLE}">',
        f'<h1 style="font-size:22px;border-bottom:2px solid #1a1a1a;padding-bottom:8px;">'
        f"GiornaleTech — {html_lib.escape(date_label)}</h1>",
    ]

    for section in list(SECTION_ORDER) + [s for s in groups if s not in SECTION_ORDER]:
        items = groups.get(section)
        if not items:
            continue
        emoji = _SECTION_EMOJI.get(section, "📰")
        parts.append(f'<h2 style="font-size:17px;margin-top:24px;">{emoji} {html_lib.escape(section)}</h2>')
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

    parts.append('<p style="color:#888;font-size:12px;margin-top:32px;">Digest generato da GiornaleTech</p>')
    parts.append("</div>")
    return "\n".join(parts)
