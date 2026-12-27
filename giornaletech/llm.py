"""Client per il server LM Studio locale (API OpenAI-compatible) + auto-avvio via CLI `lms`."""

from __future__ import annotations

import logging
import subprocess
import time

import requests

from . import config

log = logging.getLogger(__name__)


class LLMUnavailable(RuntimeError):
    pass


def list_models(base_url: str | None = None, timeout: float = 5) -> list[str] | None:
    """Ritorna gli id dei modelli caricati, o None se il server non risponde."""
    base_url = base_url or config.LMSTUDIO_URL
    try:
        response = requests.get(f"{base_url}/models", timeout=timeout)
        response.raise_for_status()
        return [m["id"] for m in response.json().get("data", [])]
    except requests.RequestException:
        return None


def _run_cli(args: list[str]) -> None:
    """Esegue il CLI `lms`; logga output ed errori senza mai sollevare."""
    cmd = [config.LMSTUDIO_CLI, *args]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            log.warning("comando %s fallito (code %d): %s", cmd, result.returncode, result.stderr.strip())
        else:
            log.info("comando %s ok", cmd)
    except FileNotFoundError:
        log.warning("CLI '%s' non trovato nel PATH", config.LMSTUDIO_CLI)
    except subprocess.TimeoutExpired:
        log.warning("comando %s in timeout", cmd)


def _wait_for(predicate, timeout: float, interval: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return False


def ensure_server(base_url: str | None = None, model: str | None = None) -> None:
    """Garantisce che il server LM Studio risponda e che il modello sia caricato.

    Usa il CLI `lms` se necessario (server spento o modello non caricato).
    Solleva LLMUnavailable se dopo l'attesa il modello non è raggiungibile.
    """
    base_url = base_url or config.LMSTUDIO_URL
    model = model or config.LMSTUDIO_MODEL

    models = list_models(base_url)
    if models is None:
        log.info("server LM Studio non risponde: provo ad avviarlo con il CLI")
        _run_cli(["server", "start"])
        if not _wait_for(lambda: list_models(base_url) is not None, config.LLM_STARTUP_WAIT):
            raise LLMUnavailable(f"il server LM Studio su {base_url} non risponde dopo {config.LLM_STARTUP_WAIT}s")
        models = list_models(base_url) or []

    if model not in models:
        log.info("modello '%s' non tra quelli caricati %s: provo a caricarlo", model, models)
        _run_cli(["load", model])
        if not _wait_for(lambda: model in (list_models(base_url) or []), config.LLM_STARTUP_WAIT):
            raise LLMUnavailable(f"modello '{model}' non caricato dopo {config.LLM_STARTUP_WAIT}s")
        log.info("modello '%s' caricato", model)


def chat(
    messages: list[dict],
    model: str | None = None,
    base_url: str | None = None,
    timeout: float | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> str:
    """Chiamata chat/completions al server LM Studio. Solleva in caso di errore."""
    base_url = base_url or config.LMSTUDIO_URL
    model = model or config.LMSTUDIO_MODEL
    timeout = timeout if timeout is not None else config.LLM_TIMEOUT
    temperature = config.LLM_TEMPERATURE if temperature is None else temperature
    max_tokens = config.LLM_MAX_TOKENS if max_tokens is None else max_tokens

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    response = requests.post(f"{base_url}/chat/completions", json=payload, timeout=timeout)
    response.raise_for_status()
    data = response.json()
    choice = data.get("choices", [{}])[0]
    usage = data.get("usage", {})
    log.debug(
        "LM Studio: finish_reason=%s usage=%s",
        choice.get("finish_reason"),
        usage,
    )
    return choice.get("message", {}).get("content") or ""
