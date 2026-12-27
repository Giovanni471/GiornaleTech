"""Raccolta notizie dalle fonti: Hacker News, GitHub Trending, arXiv, RSS."""

from __future__ import annotations

import html as html_lib
import logging
import re
from dataclasses import dataclass, field
from typing import Callable

import feedparser
import requests

from . import config

log = logging.getLogger(__name__)

_HEADERS = {"User-Agent": config.USER_AGENT}


@dataclass
class NewsItem:
    title: str
    url: str
    source: str
    summary: str = ""
    extra: dict = field(default_factory=dict)


def clean_html(text: str) -> str:
    """Rimuove tag HTML, decodifica entità e collassa gli spazi."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html_lib.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _get(url: str, params: dict | None = None) -> requests.Response:
    response = requests.get(url, params=params, headers=_HEADERS, timeout=config.REQUEST_TIMEOUT)
    response.raise_for_status()
    return response


# ---------------------------------------------------------------- Hacker News
def parse_hn_hits(data: dict) -> list[NewsItem]:
    """Funzione pura: converte la risposta JSON di Algolia in NewsItem."""
    items: list[NewsItem] = []
    for hit in data.get("hits", []):
        title = (hit.get("title") or "").strip()
        if not title:
            continue
        url = (hit.get("url") or "").strip()
        if not url:
            url = f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}"
        points = hit.get("points", 0)
        comments = hit.get("num_comments", 0)
        items.append(
            NewsItem(
                title=title,
                url=url,
                source="Hacker News",
                summary=f"{points} punti, {comments} commenti",
                extra={"points": points, "comments": comments},
            )
        )
    return items


def fetch_hackernews() -> list[NewsItem]:
    data = _get(config.HN_ALGOLIA_URL, params={"tags": "front_page", "hitsPerPage": config.HN_MAX_ITEMS}).json()
    return parse_hn_hits(data)


# ----------------------------------------------------------- GitHub Trending
_REPO_BLOCK_RE = re.compile(r'<article class="Box-row">(.*?)</article>', re.DOTALL)
_H2_RE = re.compile(r"<h2[^>]*>(.*?)</h2>", re.DOTALL)
_HREF_RE = re.compile(r'href="/([^"?]+)"')
_P_RE = re.compile(r"<p[^>]*>(.*?)</p>", re.DOTALL)
_LANG_RE = re.compile(r'itemprop="programmingLanguage"[^>]*>\s*([^<]+?)\s*<')


def parse_trending_html(page_html: str) -> list[NewsItem]:
    """Funzione pura: estrae i repo dalla pagina github.com/trending."""
    items: list[NewsItem] = []
    for block in _REPO_BLOCK_RE.findall(page_html)[: config.GITHUB_TRENDING_MAX]:
        repo = ""
        h2 = _H2_RE.search(block)
        if h2:
            href = _HREF_RE.search(h2.group(1))
            if href:
                repo = href.group(1).strip().strip("/")
        if not repo or repo.count("/") != 1:
            continue
        description = ""
        p = _P_RE.search(block)
        if p:
            description = clean_html(p.group(1))
        language = ""
        lang = _LANG_RE.search(block)
        if lang:
            language = lang.group(1).strip()
        summary = description
        if language:
            summary = f"{summary} [{language}]".strip()
        items.append(
            NewsItem(
                title=repo,
                url=f"https://github.com/{repo}",
                source="GitHub Trending",
                summary=summary,
                extra={"language": language},
            )
        )
    return items


def fetch_github_trending() -> list[NewsItem]:
    page = _get(config.GITHUB_TRENDING_URL).text
    return parse_trending_html(page)


# ---------------------------------------------------------------------- arXiv
def parse_arxiv_feed(feed) -> list[NewsItem]:
    """Funzione pura: converte un feed Atom arXiv (feedparser) in NewsItem."""
    items: list[NewsItem] = []
    for entry in feed.entries:
        title = " ".join((entry.title or "").split())
        url = (entry.link or "").strip()
        if not title or not url:
            continue
        summary = clean_html(entry.get("summary", ""))[:400]
        authors = ", ".join(a.name for a in entry.get("authors", [])[:3])
        category = ""
        tags = entry.get("tags") or []
        if tags:
            category = tags[0].term
        items.append(
            NewsItem(
                title=title,
                url=url,
                source="arXiv",
                summary=summary,
                extra={"authors": authors, "category": category},
            )
        )
    return items


def fetch_arxiv() -> list[NewsItem]:
    query = " OR ".join(f"cat:{cat}" for cat in config.ARXIV_CATEGORIES)
    response = _get(
        config.ARXIV_API_URL,
        params={
            "search_query": query,
            "start": 0,
            "max_results": config.ARXIV_MAX_RESULTS,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        },
    )
    feed = feedparser.parse(response.content)
    return parse_arxiv_feed(feed)


# ------------------------------------------------------------------------ RSS
def parse_feed_entries(feed, source_name: str) -> list[NewsItem]:
    """Funzione pura: converte un feed RSS/Atom generico in NewsItem."""
    items: list[NewsItem] = []
    for entry in feed.entries[: config.MAX_PER_FEED]:
        title = " ".join((entry.title or "").split())
        url = (entry.link or entry.id or "").strip()
        if not title or not url:
            continue
        summary = clean_html(entry.get("summary", ""))[:400]
        items.append(NewsItem(title=title, url=url, source=source_name, summary=summary))
    return items


def make_rss_fetcher(source_name: str, url: str) -> Callable[[], list[NewsItem]]:
    def fetch() -> list[NewsItem]:
        response = _get(url)
        feed = feedparser.parse(response.content)
        return parse_feed_entries(feed, source_name)

    return fetch


# ------------------------------------------------------------------ orchestrazione
def fetch_all() -> list[NewsItem]:
    """Raccoglie da tutte le fonti; ogni fonte fallisce in modo indipendente."""
    fetchers: list[tuple[str, Callable[[], list[NewsItem]]]] = [
        ("Hacker News", fetch_hackernews),
        ("GitHub Trending", fetch_github_trending),
        ("arXiv", fetch_arxiv),
    ]
    fetchers += [(name, make_rss_fetcher(name, url)) for name, url in config.RSS_FEEDS]

    all_items: list[NewsItem] = []
    for name, fetcher in fetchers:
        try:
            items = fetcher()
            log.info("fonte '%s': %d notizie", name, len(items))
            all_items.extend(items)
        except Exception as exc:  # noqa: BLE001 — una fonte morta non deve fermare le altre
            log.warning("fonte '%s' non disponibile: %s", name, exc)
    return all_items
