from datetime import date, timedelta
import json

from giornaletech.dedupe import SeenStore
from giornaletech.sources import NewsItem


def _item(url: str) -> NewsItem:
    return NewsItem(title="t", url=url, source="s")


def test_filter_mark_save_reload(tmp_path):
    path = tmp_path / "seen.json"
    store = SeenStore(path, retention_days=30)
    items = [_item("https://a"), _item("https://b")]

    # Tutto nuovo al primo passaggio
    assert len(store.filter_new(items)) == 2

    store.mark(items)
    store.save()

    # Dopo il reload, le stessa notizie non sono più nuove
    store2 = SeenStore(path, retention_days=30)
    assert store2.filter_new(items) == []

    # Una notizia mai vista passa comunque
    assert len(store2.filter_new([_item("https://c")])) == 1


def test_purge_entries_oltre_retention(tmp_path):
    path = tmp_path / "seen.json"
    old = (date.today() - timedelta(days=40)).isoformat()
    fresh = date.today().isoformat()
    path.write_text(json.dumps({"https://old": old, "https://fresh": fresh}), encoding="utf-8")

    store = SeenStore(path, retention_days=30)
    # L'entry oltre i 30 giorni è stata scartata: l'URL è di nuovo "nuovo"
    assert len(store.filter_new([_item("https://old")])) == 1
    # L'entry fresca è ancora ricordata
    assert store.filter_new([_item("https://fresh")]) == []


def test_seen_file_corrotto_non_rompe(tmp_path):
    path = tmp_path / "seen.json"
    path.write_text("{{{ non json", encoding="utf-8")
    store = SeenStore(path, retention_days=30)
    assert len(store) == 0


def test_seen_file_valido_ma_non_oggetto_non_rompe(tmp_path):
    # JSON valido ma non un dict (es. una lista): non deve mandare l'agente in crash loop
    path = tmp_path / "seen.json"
    path.write_text('["https://a", "https://b"]', encoding="utf-8")
    store = SeenStore(path, retention_days=30)
    assert len(store) == 0
    assert len(store.filter_new([_item("https://a")])) == 1
