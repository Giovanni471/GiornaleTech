"""Configurazione del provider LLM: default per provider e override via env.

I test ricaricano il modulo `config` con un ambiente controllato (le variabili
LLM_* non impostate vengono rimosse), così non dipendono dal .env della macchina.
"""

import importlib

from giornaletech import config

_LLM_ENV_KEYS = ("LLM_PROVIDER", "LLM_API_URL", "LLM_API_KEY", "LLM_MODEL")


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
    import pytest

    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        _reload_config(monkeypatch, LLM_PROVIDER="anthropic")
    # ripristina un config caricabile per i test successivi
    _reload_config(monkeypatch)