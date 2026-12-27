from giornaletech.sources import NewsItem, clean_html, parse_hn_hits, parse_trending_html

TRENDING_FIXTURE = """
<div>
  <article class="Box-row">
    <h2 class="h3 lh-condensed">
      <a href="/owner/repo-one" data-view-component="true">owner / repo-one</a>
    </h2>
    <p class="col-9 color-fg-muted my-1 pr-4">
      Descrizione del primo repository.
    </p>
    <span itemprop="programmingLanguage">Python</span>
  </article>
  <article class="Box-row">
    <h2 class="h3 lh-condensed">
      <a href="/other/repo-two">other/repo-two</a>
    </h2>
    <p>Secondo repository senza classe sul paragrafo.</p>
  </article>
</div>
"""

HN_FIXTURE = {
    "hits": [
        {"title": "Storia con URL", "url": "https://example.com/story", "points": 100, "num_comments": 42, "objectID": "1"},
        {"title": "Storia solo su HN", "url": None, "points": 10, "num_comments": 1, "objectID": "2"},
        {"title": "", "url": "https://example.com/empty", "points": 0, "num_comments": 0, "objectID": "3"},
    ]
}


def test_parse_trending_html():
    items = parse_trending_html(TRENDING_FIXTURE)
    assert len(items) == 2
    assert items[0].url == "https://github.com/owner/repo-one"
    assert items[0].source == "GitHub Trending"
    assert "Python" in items[0].summary
    assert "Descrizione del primo repository" in items[0].summary
    assert items[1].url == "https://github.com/other/repo-two"


def test_parse_hn_hits():
    items = parse_hn_hits(HN_FIXTURE)
    # la storia con titolo vuoto viene scartata
    assert len(items) == 2
    assert items[0].url == "https://example.com/story"
    assert items[0].summary == "100 punti, 42 commenti"
    # la storia senza URL esterna cade sul link di HN
    assert items[1].url == "https://news.ycombinator.com/item?id=2"


def test_clean_html():
    assert clean_html("<p>Ciao <b> Mondo </b></p>") == "Ciao Mondo"
    assert clean_html("") == ""
    assert clean_html("a &amp; b") == "a & b"
