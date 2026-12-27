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


def list_models(timeout: float = 5) -> list[str] | None:
    """Ritorna gli id dei modelli disponibili.

    None significa "server non raggiungibile" (connection error / timeout).
    Un errore HTTP (es. 404 da un proxy) viene invece propagato: il server
    sta rispondendo, non va riavviato.
    """
    try:
        response = requests.get(f"{config.LMSTUDIO_URL}/models", timeout=timeout)
        response.raise_for_status()
        return [m["id"] for m in response.json().get("data", [])]
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return None


def _run_cli(args: list[str]) -> None:
    """Esegue il CLI `lms`; logga output ed errori senza mai sollevare."""
    cmd = [config.LMSTUDIO_CLI, *args]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if result.returncode != 0:
            log.warning("comando %s fallito (code %d): %s", cmd, result.returncode, (result.stderr or "").strip())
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


def ensure_server() -> None:
    """Garantisce che il server LM Studio risponda e che il modello sia caricato.

    Usa il CLI `lms` se necessario (server spento o modello non caricato).
    Solleva LLMUnavailable se dopo l'attesa il modello non è raggiungibile.
    """
    try:
        models = list_models()
    except requests.HTTPError as exc:
        # Il server risponde ma /models dà errore: è su, non riavviarlo.
        log.warning("LM Studio risponde con errore HTTP a /models (%s): proseguo verso la chat", exc)
        return

    if models is None:
        log.info("server LM Studio non risponde: provo ad avviarlo con il CLI")
        _run_cli(["server", "start"])
        if not _wait_for(lambda: list_models() is not None, config.LLM_STARTUP_WAIT):
            raise LLMUnavailable(
                f"il server LM Studio su {config.LMSTUDIO_URL} non risponde dopo {config.LLM_STARTUP_WAIT}s"
            )
        models = list_models() or []

    if config.LMSTUDIO_MODEL not in models:
        log.info("modello '%s' non tra quelli caricati %s: provo a caricarlo", config.LMSTUDIO_MODEL, models)
        _run_cli(["load", config.LMSTUDIO_MODEL])
        if not _wait_for(lambda: config.LMSTUDIO_MODEL in (list_models() or []), config.LLM_STARTUP_WAIT):
            raise LLMUnavailable(f"modello '{config.LMSTUDIO_MODEL}' non caricato dopo {config.LLM_STARTUP_WAIT}s")
        log.info("modello '%s' caricato", config.LMSTUDIO_MODEL)


def chat(messages: list[dict]) -> str:
    """Chiamata chat/completions al server LM Studio, con i parametri di config. Solleva in caso di errore."""
    payload = {
        "model": config.LMSTUDIO_MODEL,
        "messages": messages,
        "temperature": config.LLM_TEMPERATURE,
        "max_tokens": config.LLM_MAX_TOKENS,
        "stream": False,
    }
    response = requests.post(f"{config.LMSTUDIO_URL}/chat/completions", json=payload, timeout=config.LLM_TIMEOUT)
    response.raise_for_status()
    data = response.json()
    choice = data.get("choices", [{}])[0]
    log.debug("LM Studio: finish_reason=%s usage=%s", choice.get("finish_reason"), data.get("usage"))
    return choice.get("message", {}).get("content") or ""
