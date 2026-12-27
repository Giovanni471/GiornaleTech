import pytest

from giornaletech import config


@pytest.fixture(autouse=True)
def lingua_default(monkeypatch):
    # I test non devono dipendere dal contenuto del .env sulla macchina:
    # lingua di baseline italiana, senza avviso di fallback. I test che
    # verificano altre lingue sovrascrivono questa fixture a livello di modulo.
    monkeypatch.setattr(config, "LANGUAGE", "it")
    monkeypatch.setattr(config, "LANGUAGE_FALLBACK", False)
    monkeypatch.setattr(config, "LANGUAGE_RAW", "")
