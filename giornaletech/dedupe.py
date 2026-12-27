"""Stato di deduplicazione: tiene traccia degli URL già visti, con retention."""

from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from pathlib import Path

from .sources import NewsItem

log = logging.getLogger(__name__)


class SeenStore:
    """File JSON {url: prima_data_vista} con retention a N giorni."""

    def __init__(self, path: Path, retention_days: int = 30):
        self.path = Path(path)
        self.retention_days = retention_days
        self._seen: dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            log.warning("seen.json illeggibile, lo considered vuoto: %s", exc)
            self._seen = {}
            return
        if not isinstance(raw, dict):
            # JSON valido ma non un oggetto (es. [] o "testo"): romperebbe
            # l'agente ogni giorno, quindi si riparte da vuoto.
            log.warning("seen.json non contiene un oggetto JSON, lo considered vuoto")
            self._seen = {}
            return
        cutoff = (date.today() - timedelta(days=self.retention_days)).isoformat()
        self._seen = {str(url): str(seen) for url, seen in raw.items() if str(seen) >= cutoff}

    def filter_new(self, items: list[NewsItem]) -> list[NewsItem]:
        return [item for item in items if item.url not in self._seen]

    def mark(self, items: list[NewsItem]) -> None:
        today = date.today().isoformat()
        for item in items:
            # setdefault: la prima data di vista è quella che conta per la retention
            self._seen.setdefault(item.url, today)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._seen, ensure_ascii=False, indent=0), encoding="utf-8")
        tmp.replace(self.path)

    def __len__(self) -> int:
        return len(self._seen)
