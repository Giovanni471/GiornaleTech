from giornaletech import i18n


def test_normalize_language_codice_supportato():
    assert i18n.normalize_language("en") == ("en", True)
    assert i18n.normalize_language("IT") == ("it", True)


def test_normalize_language_bcp47_con_regione():
    # "en-US" e "zh-TW" diventano la lingua primaria "en" / "zh"
    assert i18n.normalize_language("en-US") == ("en", True)
    assert i18n.normalize_language("zh-TW") == ("zh", True)


def test_normalize_language_vuota_default_inglese_senza_avviso():
    # valore assente → default inglese, MA senza avviso (è il default voluto)
    assert i18n.normalize_language("") == ("en", True)
    assert i18n.normalize_language(None) == ("en", True)
    assert i18n.normalize_language("   ") == ("en", True)


def test_normalize_language_sconosciuta_default_inglese_con_avviso():
    # valore presente ma non supportato → inglese + avviso nell'email
    assert i18n.normalize_language("xx") == ("en", False)
    assert i18n.normalize_language("klingon") == ("en", False)


def test_tabelle_complete_per_ogni_lingua_supportata():
    assert "it" in i18n.SUPPORTED_LANGUAGES
    assert "en" in i18n.SUPPORTED_LANGUAGES
    for code, info in i18n.SUPPORTED_LANGUAGES.items():
        assert info.english_name, code
        assert len(info.sections) == 3, code
        assert info.other, code
        assert info.footer, code
        assert info.tagline, code


def test_section_key_for_nella_lingua_corrente():
    assert i18n.section_key_for("Modelli AI", "it") == "ai_models"
    assert i18n.section_key_for("repo & software", "it") == "repo_software"
    assert i18n.section_key_for("Altro", "it") == "other"


def test_section_key_for_accetta_anche_i_nomi_inglesi():
    # il modello potrebbe rispondere con i nomi di sezione in inglese anche
    # quando la lingua target è un'altra
    assert i18n.section_key_for("AI Models", "ja") == "ai_models"
    assert i18n.section_key_for("Other", "de") == "other"


def test_section_key_for_sbagliata_diventa_other():
    assert i18n.section_key_for("robate qualsiasi", "it") == "other"
    assert i18n.section_key_for("", "it") == "other"


def test_display_names_della_lingua_configurata():
    assert i18n.section_display("fr", "ai_models") == "Modèles d'IA"
    assert i18n.section_display("fr", "other") == "Autre"
    assert i18n.other_name("de") == "Sonstiges"
    assert i18n.tagline("en") == "daily tech news digest"
    assert i18n.footer("it") == "Digest generato da GiornaleTech"


def test_display_names_lingua_sconosciuta_falla_su_inglese():
    # difesa: un codice non supportato non deve mai sollevare
    assert i18n.section_display("xx", "ai_models") == "AI Models"
    assert i18n.tagline("xx") == i18n.tagline("en")
