"""Orchestrazione dell'agente GiornaleTech: fetch → dedupe → curation LLM → email."""

from __future__ import annotations

import logging
import sys
from datetime import date

from . import config
from .curation import curate
from .dedupe import SeenStore
from .email_builder import build_html, build_subject
from .mailer import send_html
from .sources import fetch_all

log = logging.getLogger("giornaletech")


def setup_logging() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(config.DATA_DIR / "giornaletech.log", encoding="utf-8"),
        ],
    )


def run() -> int:
    setup_logging()
    if config.LANGUAGE_FALLBACK:
        log.warning(
            "valore LANGUAGE='%s' non tra le lingue supportate: digest in inglese con avviso nell'email",
            config.LANGUAGE_RAW,
        )
    else:
        log.info("lingua del digest: %s", config.LANGUAGE)
    try:
        items = fetch_all()
        log.info("raccolte %d notizie grezze da tutte le fonti", len(items))

        store = SeenStore(config.DATA_DIR / "seen.json", config.SEEN_RETENTION_DAYS)
        new_items = store.filter_new(items)
        log.info("%d notizie nuove dopo deduplicazione (%d già viste nella retention)", len(new_items), len(store))

        if not new_items:
            log.info("nessuna notizia nuova: nessuna email da inviare")
            return 0

        curated = curate(new_items)
        date_label = date.today().strftime("%d/%m/%Y")
        html_body = build_html(curated, date_label)

        last_email = config.DATA_DIR / "last_email.html"
        last_email.write_text(html_body, encoding="utf-8")
        log.info("HTML della email salvato in %s (%d voci)", last_email, len(curated))

        try:
            send_html(build_subject(date_label), html_body)
        except Exception as exc:  # noqa: BLE001 — log e exit code, niente crash misterioso
            log.error("invio email fallito: %s", exc)
            log.info("le notizie NON sono state marcate come viste: riproveranno domani")
            return 1

        store.mark(new_items)
        store.save()
        log.info("agente completato: %d notizie marcate come viste", len(new_items))
        return 0
    except Exception:  # noqa: BLE001
        log.exception("errore fatale nell'esecuzione dell'agente")
        return 1


if __name__ == "__main__":
    sys.exit(run())
