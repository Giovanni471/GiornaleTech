import pytest

from giornaletech import config
from giornaletech.curation import CuratedItem
from giornaletech.email_builder import build_html, build_subject


@pytest.fixture(autouse=True)
def lingua_default(monkeypatch):
    # i test non devono dipendere dal contenuto del .env sulla macchina
    monkeypatch.setattr(config, "LANGUAGE", "en")
    monkeypatch.setattr(config, "LANGUAGE_FALLBACK", False)
    monkeypatch.setattr(config, "LANGUAGE_RAW", "")


def _curated():
    # le sezioni sono chiavi canoniche interne, indipendenti dalla lingua
    return [
        CuratedItem("ai_models", "Nuovo <modello> & amici", "Riassunto", "https://example.com/a"),
        CuratedItem("repo_software", "repo-example", "Altro riassunto", "https://example.com/b"),
        CuratedItem("tech_research", "Paper XYZ", "", "https://example.com/c"),
    ]


def test_build_html_escape_e_sezioni():
    html_out = build_html(_curated(), "27/12/2026")
    # escaping HTML nei titoli
    assert "Nuovo &lt;modello&gt; &amp; amici" in html_out
    # link cliccabili
    assert 'href="https://example.com/a"' in html_out
    # intestazioni di sezione nella lingua configurata (en)
    assert "AI Models" in html_out
    assert "Repos &amp; Software" in html_out
    assert "Tech &amp; Research" in html_out


def test_build_subject_contiene_tagline_e_data():
    assert build_subject("27/12/2026") == "GiornaleTech — daily tech news digest — 27/12/2026"


def test_build_html_con_liste_vue():
    html_out = build_html([], "01/01/2026")
    assert "GiornaleTech" in html_out


def test_sezioni_e_footer_nella_lingua_configurata(monkeypatch):
    monkeypatch.setattr(config, "LANGUAGE", "fr")
    html_out = build_html(_curated(), "27/12/2026")
    assert "Modèles d'IA" in html_out
    assert "Digest généré par GiornaleTech" in html_out
    assert build_subject("27/12/2026") == "GiornaleTech — digest tech quotidien — 27/12/2026"


def test_avviso_in_inglese_se_lingua_non_trovata(monkeypatch):
    monkeypatch.setattr(config, "LANGUAGE", "en")
    monkeypatch.setattr(config, "LANGUAGE_FALLBACK", True)
    monkeypatch.setattr(config, "LANGUAGE_RAW", "klingon")
    html_out = build_html(_curated(), "27/12/2026")
    assert "Notice" in html_out
    assert "klingon" in html_out
    assert "not found" in html_out


def test_nessun_avviso_con_valore_valido():
    html_out = build_html(_curated(), "27/12/2026")
    assert "Notice" not in html_out
