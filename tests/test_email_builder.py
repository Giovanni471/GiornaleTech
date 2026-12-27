from giornaletech.curation import CuratedItem
from giornaletech.email_builder import build_html, build_subject


def _curated():
    return [
        CuratedItem("Modelli AI", "Nuovo <modello> & amici", "Riassunto in italiano", "https://example.com/a"),
        CuratedItem("Repo & Software", "repo-example", "Altro riassunto", "https://example.com/b"),
        CuratedItem("Tech & Ricerca", "Paper XYZ", "", "https://example.com/c"),
    ]


def test_build_html_escape_e_sezioni():
    html_out = build_html(_curated(), "27/12/2026")
    # escaping HTML nei titoli
    assert "Nuovo &lt;modello&gt; &amp; amici" in html_out
    # link cliccabili
    assert 'href="https://example.com/a"' in html_out
    # intestazioni di sezione presenti
    assert "Modelli AI" in html_out
    assert "Repo &amp; Software" in html_out
    # oggetto della mail
    assert build_subject("27/12/2026") == "GiornaleTech — 27/12/2026"


def test_build_html_con_liste_vue():
    html_out = build_html([], "01/01/2026")
    assert "GiornaleTech" in html_out
