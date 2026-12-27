import pytest

from giornaletech import curation
from giornaletech.sources import NewsItem


@pytest.fixture(autouse=True)
def lingua_default(monkeypatch):
    # i test non devono dipendere dal contenuto del .env sulla macchina
    monkeypatch.setattr(curation.config, "LANGUAGE", "it")


def test_parse_model_response_valido_con_text_attorno(monkeypatch):
    text = 'Ecco il risultato: [{"section": "Modelli AI", "title": "Titolo", "summary": "Riassunto", "url": "https://x"}] fine'
    out = curation.parse_model_response(text)
    assert out is not None
    assert len(out) == 1
    assert out[0].url == "https://x"
    # la sezione viene normalizzata alla chiave canonica interna
    assert out[0].section == "ai_models"


def test_parse_model_response_spazzatura_resta_none():
    assert curation.parse_model_response("nessun json qui") is None
    assert curation.parse_model_response("[{troncato") is None


def test_parse_scarta_voci_senza_url_o_titolo():
    text = '[{"section": "X", "title": "", "summary": "", "url": "https://ok"}, {"section": "X", "title": "T", "summary": "", "url": "mailto:no"}]'
    out = curation.parse_model_response(text)
    assert out is None or all(i.url.startswith("http") and i.title for i in out)


def test_normalize_section_mappa_sulla_chiave_canonica():
    assert curation.normalize_section("modelli ai") == "ai_models"
    assert curation.normalize_section("Tech & Ricerca") == "tech_research"
    assert curation.normalize_section("ROBATE QUALSIASI") == "other"


def test_normalize_section_usa_la_lingua_configurata(monkeypatch):
    monkeypatch.setattr(curation.config, "LANGUAGE", "fr")
    assert curation.normalize_section("Modèles d'IA") == "ai_models"


def test_fallback_curated_rispetta_il_tetto():
    items = [NewsItem(title=f"t{i}", url=f"https://{i}", source="s") for i in range(50)]
    out = curation.fallback_curated(items)
    assert len(out) == curation.config.MAX_ITEMS_IN_EMAIL
    assert all(i.section == "other" for i in out)


def test_interleave_by_source_rappresenta_tutte_le_fonti():
    # 3 fonti, tetto 6: il taglio piatto escluderebbe l'ultima fonte,
    # l'interleaving deve rappresentarle tutte
    items = [NewsItem(title=f"{s}{i}", url=f"https://{s}/{i}", source=s) for s in ("A", "B", "C") for i in range(10)]
    out = curation.interleave_by_source(items, 6)
    assert len(out) == 6
    sources = {i.source for i in out}
    assert sources == {"A", "B", "C"}


def test_interleave_by_source_sotto_tetto_restituisce_tutto():
    items = [NewsItem(title="t", url="https://a", source="A")]
    assert len(curation.interleave_by_source(items, 100)) == 1


def test_build_system_prompt_contiene_lingua_target_e_nomi_sezioni(monkeypatch):
    monkeypatch.setattr(curation.config, "LANGUAGE", "fr")
    prompt = curation.build_system_prompt()
    assert "French" in prompt
    # i nomi di sezione attesi sono quelli della lingua target
    assert "Modèles d'IA" in prompt
    assert "Dépôts et logiciels" in prompt


def test_build_user_prompt_invariato_rispetto_alle_fonti():
    items = [NewsItem(title="t", url="https://a", source="A", summary="s")]
    prompt = curation.build_user_prompt(items)
    assert "[1] (A) t" in prompt