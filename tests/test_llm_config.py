"""Configurazione del provider LLM: default per provider e override via env.

I test ricaricano il modulo `config` con un ambiente controllato: `load_dotenv`
è disattivato, così i test non dipendono dal .env della macchina, e gli
attributi LLM_* di config vengono ripristinati dopo ogni test.
"""

import importlib
import logging

import dotenv
import pytest

from giornaletech import config

_LLM_ENV_KEYS = ("LLM_PROVIDER", "LLM_API_URL", "LLM_API_KEY", "LLM_MODEL", "LMSTUDIO_URL", "LMSTUDIO_MODEL")
_LLM_CONFIG_KEYS = ("LLM_PROVIDER", "LLM_API_URL", "LLM_API_KEY", "LLM_MODEL")


@pytest.fixture(autouse=True)
def hermetic_config(monkeypatch):
    """Rende ermetica la config per questo file: load_dotenv disattivato (i test
    non leggono il .env della macchina) e attributi di config ripristinati a fine test."""
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: None)
    saved = {key: getattr(config, key) for key in _LLM_CONFIG_KEYS}
    yield
    for key, value in saved.items():
        setattr(config, key, value)


def _reload_config(monkeypatch, **env):
    """Ricarica config con un ambiente LLM_* controllato: le chiavi non passate
    in `env` vengono rimosse da os.environ (monkeypatch le ripristina a fine test)."""
    for key in _LLM_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return importlib.reload(config)


def test_provider_di_default_e_lmstudio(monkeypatch):
    cfg = _reload_config(monkeypatch)
    assert cfg.LLM_PROVIDER == "lmstudio"
    assert cfg.LLM_API_URL == "http://localhost:1234/v1"
    assert cfg.LLM_MODEL == "qwen/qwen4-35b-a3b"
    assert cfg.LLM_API_KEY == ""


def test_provider_openai_usa_default_openai(monkeypatch):
    cfg = _reload_config(monkeypatch, LLM_PROVIDER="openai")
    assert cfg.LLM_PROVIDER == "openai"
    assert cfg.LLM_API_URL == "https://api.openai.com/v1"
    assert cfg.LLM_MODEL == "gpt-4o-mini"


def test_override_url_modello_e_chiave_via_env(monkeypatch):
    cfg = _reload_config(
        monkeypatch,
        LLM_PROVIDER="openai",
        LLM_API_URL="https://proxy.aziendale.local/v1",
        LLM_MODEL="mia-modello",
        LLM_API_KEY="sk-test",
    )
    assert cfg.LLM_API_URL == "https://proxy.aziendale.local/v1"
    assert cfg.LLM_MODEL == "mia-modello"
    assert cfg.LLM_API_KEY == "sk-test"


def test_override_funziona_anche_con_provider_lmstudio(monkeypatch):
    cfg = _reload_config(
        monkeypatch,
        LLM_API_URL="http://localhost:1234/v1",
        LLM_MODEL="altro-modello",
    )
    assert cfg.LLM_PROVIDER == "lmstudio"
    assert cfg.LLM_API_URL == "http://localhost:1234/v1"
    assert cfg.LLM_MODEL == "altro-modello"


def test_provider_sconosciuto_solleva_valueerror(monkeypatch):
    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        _reload_config(monkeypatch, LLM_PROVIDER="anthropic")
    # ripristina un config caricabile per i test successivi
    _reload_config(monkeypatch)


def test_url_con_slash_finale_viene_normalizzata(monkeypatch):
    cfg = _reload_config(monkeypatch, LLM_API_URL="https://api.openai.com/v1/")
    assert cfg.LLM_API_URL == "https://api.openai.com/v1"


def test_vecchie_variabili_lmstudio_non_lettate_e_avvisano(monkeypatch, caplog):
    with caplog.at_level(logging.WARNING, logger="giornaletech.config"):
        cfg = _reload_config(monkeypatch, LMSTUDIO_URL="http://localhost:1234/v1", LMSTUDIO_MODEL="vecchio")
    # le vecchie variabili non influenzano più nulla...
    assert cfg.LLM_MODEL == "qwen/qwen4-35b-a3b"
    # ...ma la loro presenza genera un avviso, come per LANGUAGE non supportato
    assert any("LLM_API_URL" in record.getMessage() for record in caplog.records)
