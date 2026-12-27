from giornaletech import curation
from giornaletech.sources import NewsItem


def test_parse_model_response_valido_con_text_attorno():
    text = 'Ecco il risultato: [{"section": "Modelli AI", "title": "Titolo", "summary": "Riassunto", "url": "https://x"}] fine'
    out = curation.parse_model_response(text)
    assert out is not None
    assert len(out) == 1
    assert out[0].url == "https://x"
    assert out[0].section == "Modelli AI"


def test_parse_model_response_spazzatura_resta_none():
    assert curation.parse_model_response("nessun json qui") is None
    assert curation.parse_model_response("[{troncato") is None


def test_parse_scarta_voci_senza_url_o_titolo():
    text = '[{"section": "X", "title": "", "summary": "", "url": "https://ok"}, {"section": "X", "title": "T", "summary": "", "url": "mailto:no"}]'
    out = curation.parse_model_response(text)
    assert out is None or all(i.url.startswith("http") and i.title for i in out)


def test_normalize_section_sconosciuta_diventa_altro():
    assert curation.normalize_section("modelli ai") == "Modelli AI"
    assert curation.normalize_section("ROBATE QUALSIASI") == "Altro"


def test_fallback_curated_rispetta_il_tetto():
    items = [NewsItem(title=f"t{i}", url=f"https://{i}", source="s") for i in range(50)]
    out = curation.fallback_curated(items)
    assert len(out) == curation.config.MAX_ITEMS_IN_EMAIL
    assert all(i.section == "Altro" for i in out)
