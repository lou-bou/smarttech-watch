"""Tests unitaires de la collecte. Le réseau est simulé."""
from types import SimpleNamespace

import pytest

from app.services import collector
from app.services.text import clean_release_notes

FEED = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>
<item><title>Synthetic data &amp;amp; banks</title><link>https://ex.com/a</link>
<description>&lt;p&gt;Bonjour&lt;/p&gt;</description><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item>
</channel></rss>"""

PAGE = """<html><head><meta property="og:description" content="Une description">
<script type="application/ld+json">{"datePublished": "2026-11-02T08:00:00Z"}</script></head>
<body><h1>Données synthétiques</h1><article><p>Un paragraphe assez long pour être conservé par la collecte du site.</p>
<p>Court.</p></article></body></html>"""


def source(kind, url, name="Test"):
    return SimpleNamespace(source_type=kind, url=url, name=name)


def reply(content=b"", text="", json=None):
    return SimpleNamespace(content=content, text=text, json=lambda: json)


def test_flux_rss(monkeypatch):
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(FEED))
    [item] = collector.collect_source(source("RSS", "https://ex.com/feed"), set())
    assert item["title"] == "Synthetic data & banks"
    assert item["description"] == "Bonjour"
    assert item["published_at"].day == 7


def test_version_github_nommee(monkeypatch):
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(FEED))
    [item] = collector.collect_source(source("RSS", "https://github.com/a/b/releases.atom", "GitHub : SDV"), set())
    assert item["title"].startswith("SDV : nouvelle version")


def test_note_de_version_nettoyee():
    raw = ("What's Changed build(deps): bump x by @dependabot [bot] in #7 "
           "fix: export CSV by @ana in #8 Full Changelog : 1...2")
    assert clean_release_notes(raw) == "What's Changed fix: export CSV"


def test_flux_illisible(monkeypatch):
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(b"<html><b>pas un flux"))
    result = None
    try:
        result = collector.collect_source(source("RSS", "https://ex.com"), set())
    except collector.CollectError:
        result = []
    assert result == []


def test_crossref(monkeypatch):
    payload = {"message": {"items": [{"title": ["Synthetic tables"], "URL": "https://doi.org/1",
                                      "abstract": "<jats:p>Abstract Un texte</jats:p>",
                                      "issued": {"date-parts": [[2026, 3]]}}]}}
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(json=payload))
    [item] = collector.collect_source(source("Crossref", "requête"), set())
    assert item["description"] == "Un texte"
    assert (item["published_at"].year, item["published_at"].month) == (2026, 3)


def test_liens_d_articles():
    html = """<a href="/blog/what-is-synthetic-data">1</a><a href="/blog/what-is-synthetic-data#x">doublon</a>
    <a href="/blog/category/news-and-more-things">catégorie</a><a href="/pricing-for-all-teams">autre</a>
    <a href="https://ailleurs.com/blog/un-autre-article">externe</a><a href="/blog/page">pagination</a>"""
    assert collector.find_article_links(html, "https://ex.com/blog/") == ["https://ex.com/blog/what-is-synthetic-data"]


def test_lecture_de_page():
    page = collector.parse_page(PAGE)
    assert page["title"] == "Données synthétiques"
    assert page["description"] == "Une description"
    assert "Court." not in page["content"]
    assert page["published_at"].month == 11


@pytest.mark.parametrize("url", ["http://127.0.0.1/x", "http://10.0.0.1", "file:///etc/passwd", "http://[::1]/"])
def test_adresse_interne_refusee(url):
    with pytest.raises(collector.CollectError):
        collector.check_public_url(url)


def test_robots_txt_respecte(monkeypatch):
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(text="User-agent: *\nDisallow: /blog"))
    with pytest.raises(collector.CollectError, match="robots"):
        collector.collect_source(source("Website", "https://ex.com/blog"), set())
