"""Curation delle notizie tramite LLM locale: filtro, raggruppamento, riassunti.

La lingua di titoli, riassunti e nomi sezione segue la variabile LANGUAGE del
.env (vedi i18n.py); le fonti delle notizie non cambiano mai.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from . import config, i18n, llm
from .sources import NewsItem

log = logging.getLogger(__name__)

_ARXIV_DAILY_CAP = 10


def build_system_prompt(language: str | None = None) -> str:
    """Prompt di curation: output (titoli, riassunti, nomi sezione) in LANGUAGE."""
    language = language or config.LANGUAGE
    lang_name = i18n.language_english_name(language)
    section_names = ", ".join(
        f'"{i18n.section_display(language, key)}"' for key in i18n.SECTION_KEYS
    )
    other_name = i18n.other_name(language)
    return f"""Sei il curatore editoriale di "GiornaleTech", un digest quotidiano di notizie tech per professionisti del settore.

Ti verranno fornite notizie grezze raccolte da diverse fonti (Hacker News, GitHub Trending, arXiv, blog dei laboratori AI, testate tech). Il tuo lavoro:

1. Seleziona le {config.MAX_ITEMS_IN_EMAIL} notizie più rilevanti per una persona in ambito tech: nuovi modelli AI, nuovi software o repository GitHub validi, nuove tecnologie, risultati di ricerca importanti. Dalle fonti arXiv includerne al massimo {_ARXIV_DAILY_CAP}.
2. Scarta doppioni (la stessa storia raccontata da più fonti), promozioni, offerte commerciali e contenuti di basso valore informativo.
3. Raggruppa le notizie selezionate in esattamente tre sezioni, in questo ordine, usando ESATTAMENTE questi nomi: {section_names}.
4. Per ogni notizia scrivi: un titolo breve in {lang_name} ({language}), un riassunto di 1-2 frasi in {lang_name}, e l'URL ESATTO di una delle notizie fornite (non inventarne mai uno).

Formato di risposta: SOLO un array JSON valido, nessun testo prima o dopo, in questo formato:
[{{"section": "…", "title": "…", "summary": "…", "url": "https://…"}}]

Importante: tutti i testi (titoli, riassunti e nomi di sezione) devono essere in {lang_name}."""


@dataclass
class CuratedItem:
    section: str
    title: str
    summary: str
    url: str


def normalize_section(section: str, language: str | None = None) -> str:
    """Mappa il nome sezione restituito dal modello sulla chiave canonica interna."""
    return i18n.section_key_for(section, language or config.LANGUAGE)


def interleave_by_source(items: list[NewsItem], limit: int) -> list[NewsItem]:
    """Round-robin tra le fonti prima del taglio: nessuna fonte viene esclusa
    solo perché arriva per ultima nell'ordine di raccolta."""
    groups: dict[str, list[NewsItem]] = {}
    for item in items:
        groups.setdefault(item.source, []).append(item)
    queues = list(groups.values())

    result: list[NewsItem] = []
    while len(result) < limit and any(queues):
        for queue in queues:
            if queue and len(result) < limit:
                result.append(queue.pop(0))
    return result


def build_user_prompt(items: list[NewsItem]) -> str:
    selected = interleave_by_source(items, config.MAX_ITEMS_FOR_LLM)
    lines = []
    for index, item in enumerate(selected, start=1):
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


def _save_raw_response(response: str) -> None:
    """Salva la risposta grezza del modello su file, per diagnosi future."""
    try:
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        (config.DATA_DIR / "last_llm_response.txt").write_text(response, encoding="utf-8")
    except OSError as exc:
        log.warning("impossibile salvare la risposta grezza del modello: %s", exc)


def fallback_curated(items: list[NewsItem]) -> list[CuratedItem]:
    """Piano B senza LLM: elenco semplice delle prime notizie, tutte in "other".

    Nota: senza LLM non c'è traduzione, quindi titoli e riassunti restano
    nella lingua originale delle fonti.
    """
    return [
        CuratedItem(
            section="other",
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
                {"role": "system", "content": build_system_prompt()},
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
