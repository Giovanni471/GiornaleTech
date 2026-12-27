"""Curation delle notizie tramite LLM locale: filtro, raggruppamento, riassunti in italiano."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from . import config, llm
from .sources import NewsItem

log = logging.getLogger(__name__)

SECTION_ORDER = ["Modelli AI", "Repo & Software", "Tech & Ricerca", "Altro"]

SYSTEM_PROMPT = """Sei il curatore editoriale di "GiornaleTech", un digest quotidiano di notizie tech per professionisti del settore.

Ti verranno fornite notizie grezze raccolte da diverse fonti (Hacker News, GitHub Trending, arXiv, blog dei laboratori AI, testate tech). Il tuo lavoro:

1. Seleziona le 20 notizie più rilevanti per una persona in ambito tech: nuovi modelli AI, nuovi software o repository GitHub validi, nuove tecnologie, risultati di ricerca importanti.
2. Scarta doppioni (la stessa storia raccontata da più fonti), promozioni, offerte commerciali e contenuti di basso valore informativo.
3. Raggruppa le notizie selezionate in esattamente tre sezioni, in questo ordine:
   - "Modelli AI"
   - "Repo & Software"
   - "Tech & Ricerca"
4. Per ogni notizia scrivi: un titolo breve in italiano, un riassunto di 1-2 frasi in italiano, e l'URL ESATTO di una delle notizie fornite (non inventarne mai uno).

Formato di risposta: SOLO un array JSON valido, nessun testo prima o dopo, in questo formato:
[{"section": "Modelli AI", "title": "...", "summary": "...", "url": "https://..."}]"""


@dataclass
class CuratedItem:
    section: str
    title: str
    summary: str
    url: str


def normalize_section(section: str) -> str:
    """Mappa il nome sezione restituito dal modello su una sezione canonica."""
    cleaned = section.strip().lower()
    for canonical in SECTION_ORDER[:3]:
        if cleaned == canonical.lower():
            return canonical
    return "Altro"


def build_user_prompt(items: list[NewsItem]) -> str:
    lines = []
    for index, item in enumerate(items[: config.MAX_ITEMS_FOR_LLM], start=1):
        summary = item.summary[:300]
        line = f"[{index}] ({item.source}) {item.title} — {item.url}"
        if summary:
            line += f" — {summary}"
        lines.append(line)
    body = "\n".join(lines)
    return (
        "Ecco le notizie grezze raccolte oggi dalle fonti monitorate. "
        f"Seleziona le {config.MAX_ITEMS_IN_EMAIL} più rilevanti, raggruppale nelle tre sezioni richieste "
        "e rispondi SOLO con l'array JSON richiesto.\n\n" + body
    )


def _save_raw_response(response: str) -> None:
    """Salva la risposta grezza del modello su file, per diagnosi future."""
    try:
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        (config.DATA_DIR / "last_llm_response.txt").write_text(response, encoding="utf-8")
    except OSError as exc:
        log.warning("impossibile salvare la risposta grezza del modello: %s", exc)


def parse_model_response(text: str) -> list[CuratedItem] | None:
    """Estrae l'array JSON dalla risposta del modello. None se non parsabile."""
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end <= start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(data, list):
        return None

    curated: list[CuratedItem] = []
    for entry in data:
        if not isinstance(entry, dict):
            continue
        url = str(entry.get("url", "")).strip()
        title = str(entry.get("title", "")).strip()
        if not url.startswith("http") or not title:
            continue
        section = normalize_section(str(entry.get("section", "")))
        summary = str(entry.get("summary", "")).strip()
        curated.append(CuratedItem(section=section, title=title, summary=summary, url=url))
        if len(curated) >= config.MAX_ITEMS_IN_EMAIL:
            break
    return curated or None


def fallback_curated(items: list[NewsItem]) -> list[CuratedItem]:
    """Piano B senza LLM: elenco semplice delle prime notizie, tutte in 'Altro'."""
    return [
        CuratedItem(
            section="Altro",
            title=item.title,
            summary=item.summary,
            url=item.url,
        )
        for item in items[: config.MAX_ITEMS_IN_EMAIL]
    ]


def curate(items: list[NewsItem]) -> list[CuratedItem]:
    """Cura le notizie con il modello locale; in caso di errore usa il fallback."""
    try:
        llm.ensure_server()
        response = llm.chat(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(items)},
            ]
        )
        parsed = parse_model_response(response)
        if parsed:
            log.info("curation LLM: %d notizie selezionate", len(parsed))
            return parsed
        _save_raw_response(response)
        log.warning("risposta del modello non parsabile come JSON, uso il fallback")
    except Exception as exc:  # noqa: BLE001 — un errore del LLM non deve rompere il digest
        log.warning("curation LLM non disponibile (%s), uso il fallback", exc)
    return fallback_curated(items)
