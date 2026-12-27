"""Configurazione centrale: legge il file .env ed espone le costanti."""

import os
from pathlib import Path

from dotenv import load_dotenv

from . import i18n

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

load_dotenv(BASE_DIR / ".env")

# ---------------------------------------------------------------------- lingua
# Codice BCP-47 (es. "it", "en", "ja", "en-US"): la lingua di titoli, riassunti,
# nomi sezione, footer e oggetto della email. Le fonti delle notizie NON cambiano.
LANGUAGE_RAW = os.getenv("LANGUAGE", "")
LANGUAGE, _language_found = i18n.normalize_language(LANGUAGE_RAW)
# Avviso nell'email solo se il valore era presente ma non supportato:
# un valore assente è il default voluto (inglese), non un errore.
LANGUAGE_FALLBACK = bool(LANGUAGE_RAW.strip()) and not _language_found

# ---------------------------------------------------------------- email (SMTP)
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
# `or` gestisce anche il caso di variabile presente ma vuota nel .env
SMTP_PORT = int(os.getenv("SMTP_PORT") or "587")
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_TO = os.getenv("EMAIL_TO", "")

_PLACEHOLDER_VALUES = {"", "your_email@gmail.com", "your_app_password", "placeholder"}


def _is_placeholder(value: str) -> bool:
    return value.strip().lower() in _PLACEHOLDER_VALUES or value.strip().lower().startswith("your_")


def email_configured() -> bool:
    """True solo se le credenziali SMTP sono state compilate nel .env."""
    return not (
        _is_placeholder(SMTP_USER)
        or _is_placeholder(SMTP_PASSWORD)
        or _is_placeholder(EMAIL_TO)
    )


# ------------------------------------------------------------------- LM Studio
LMSTUDIO_URL = os.getenv("LMSTUDIO_URL", "http://localhost:1234/v1")
LMSTUDIO_MODEL = os.getenv("LMSTUDIO_MODEL", "qwen/qwen4-35b-a3b")
LMSTUDIO_CLI = os.getenv("LMSTUDIO_CLI", "lms")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT") or "300")
LLM_STARTUP_WAIT = 180  # secondi max di attesa per avvio server / caricamento modello
LLM_TEMPERATURE = 0.3
# I modelli "reasoning" (es. Qwen4) consumano token di reasoning prima dell'output:
# serve un budget generoso per lasciare spazio al contenuto finale.
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS") or "8192")

# --------------------------------------------------------------------- fonti
HN_ALGOLIA_URL = "https://hn.algolia.com/api/v1/search"
HN_MAX_ITEMS = 30

GITHUB_TRENDING_URL = "https://github.com/trending?since=daily"
GITHUB_TRENDING_MAX = 25

ARXIV_API_URL = "https://export.arxiv.org/api/query"
ARXIV_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL"]
ARXIV_MAX_RESULTS = 30

RSS_FEEDS = [
    ("The Verge", "https://www.theverge.com/rss/index.xml"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
    ("TechCrunch", "https://techcrunch.com/feed/"),
    ("MIT Technology Review", "https://www.technologyreview.com/feed/"),
    ("OpenAI News", "https://openai.com/news/rss.xml"),
    ("Google DeepMind", "https://deepmind.google/blog/rss.xml"),
    # Anthropic e Meta AI non hanno RSS ufficiali: si usa Google News con filtro site:
    ("Anthropic", "https://news.google.com/rss/search?q=site:anthropic.com&hl=en&gl=US&ceid=US:en"),
    ("Meta AI", "https://news.google.com/rss/search?q=site:ai.meta.com&hl=en&gl=US&ceid=US:en"),
]

MAX_PER_FEED = 15  # tetto per singolo feed RSS, per limitare il prompt LLM
MAX_ITEMS_FOR_LLM = 120  # tetto totale di notizie grezze passate al modello

# ---------------------------------------------------------------------- stato
SEEN_RETENTION_DAYS = 30
MAX_ITEMS_IN_EMAIL = 20
REQUEST_TIMEOUT = 20

USER_AGENT = "GiornaleTech/1.0 (digest quotidiano di news tech; Python requests)"
