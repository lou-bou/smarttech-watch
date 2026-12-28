"""Tests unitaires de la collecte. Le réseau est simulé."""
from datetime import date
from types import SimpleNamespace

import pytest

from app.services import collector
from app.services.text import clean_release_notes, is_maintenance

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


def release(tag, body, pre=False):
    return {"tag_name": tag, "name": tag, "body": body, "draft": False, "prerelease": pre,
            "html_url": f"https://github.com/a/b/releases/tag/{tag}", "published_at": "2026-12-01T10:00:00Z"}


def test_versions_github(monkeypatch):
    releases = [
        release("v2.0", "## What's Changed\n* feat: new sampler by @ana in https://github.com/a/b/pull/7\n* ci: cache"),
        release("v1.9", "## What's Changed\n* build(deps): bump x\n* chore: refresh lock"),
        release("v1.8rc1", "* feat: x"), release("v1.7", "* feat: y", pre=True)]
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(json=releases))
    [item] = collector.collect_source(source("GitHub", "a/b", "GitHub : SDV"), set())
    assert item["title"] == "SDV : nouvelle version v2.0"
    assert "feat: new sampler" in item["description"] and "@ana" not in item["description"]


def test_projet_github_mal_ecrit():
    with pytest.raises(collector.CollectError, match="propriétaire/projet"):
        collector.collect_source(source("GitHub", "https://github.com/a/b"), set())


def test_note_de_maintenance():
    assert is_maintenance("### Maintenance\n* Remove Python 3.9 support")
    assert not is_maintenance("### Bugs Fixed\n* Dates cannot be sampled\n### Maintenance\n* Update workflow")
    assert not is_maintenance("Texte libre sans liste")


def test_openalex(monkeypatch):
    payload = {"results": [{"id": "https://openalex.org/W1", "doi": None, "title": "Synthetic tables",
                            "publication_date": "2026-05-02", "abstract_inverted_index": {"mots": [1], "Deux": [0]}}]}
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(json=payload))
    [item] = collector.collect_source(source("OpenAlex", "synthetic"), set())
    assert item["description"] == "Deux mots" and item["url"].endswith("W1")


def test_europe_pmc(monkeypatch):
    payload = {"resultList": {"result": [{"title": "Synthetic patients.", "doi": "10.1/x", "source": "MED", "id": "1",
                                          "abstractText": "<h4>But</h4>Tester", "firstPublicationDate": "2026-06-01"}]}}
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(json=payload))
    [item] = collector.collect_source(source("EuropePMC", "synthetic"), set())
    assert (item["title"], item["url"], item["description"]) == (
        "Synthetic patients", "https://doi.org/10.1/x", "But Tester")


def test_hacker_news_sans_lien(monkeypatch):
    payload = {"hits": [{"title": "Ask HN: synthetic data?", "url": None, "objectID": "42", "created_at": "2026-06-01T00:00:00Z"}]}
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(json=payload))
    [item] = collector.collect_source(source("HackerNews", "synthetic"), set())
    assert item["url"] == "https://news.ycombinator.com/item?id=42"


def test_brevets(monkeypatch):
    rows = {"results": {"bindings": [{
        "p": {"value": "http://data.epo.org/linked-data/data/publication/EP/4839900/A1/-"},
        "t": {"value": "SYNTHETIC TRANSACTION DATA"}, "d": {"value": "2026-11-18"}}]}}
    page = '<html><head><meta name="DC.description" content="Un procédé."></head></html>'
    monkeypatch.setattr(collector, "fetch", lambda *a, **k: reply(json=rows))
    monkeypatch.setattr(collector, "fetch_html", lambda url: page)
    monkeypatch.setattr(collector.time, "sleep", lambda s: None)
    [item] = collector.collect_source(source("EPO", "synthetic data"), set())
    assert item["title"] == "Brevet : Synthetic transaction data"
    assert item["url"] == "https://patents.google.com/patent/EP4839900A1/en"
    assert item["description"] == "Un procédé."
    assert collector.collect_source(source("EPO", "synthetic data"), {item["url"]}) == []


def test_requete_brevets():
    query = collector._patent_query("synthetic data", date(2026, 12, 28))
    assert '"2026-12-23"^^xsd:date' in query and '"2026-12-28"' not in query  # le dernier mercredi
    with pytest.raises(collector.CollectError):
        collector._patent_query('x") } DELETE')


def test_plan_de_site_en_plusieurs_fichiers(monkeypatch):
    pages = {
        "https://ex.com/s.xml": "<sitemapindex><loc>https://ex.com/s.xml?page=1</loc></sitemapindex>",
        "https://ex.com/s.xml?page=1": "<loc>https://ex.com/synthetic-data-report</loc><loc>https://ex.com/autre</loc>"
                                       "<loc>https://ailleurs.com/synthetic-data</loc>",
        "https://ex.com/robots.txt": ""}
    monkeypatch.setattr(collector, "fetch", lambda url, **k: reply(text=pages[url]))
    monkeypatch.setattr(collector, "fetch_html", lambda url: PAGE)
    monkeypatch.setattr(collector.time, "sleep", lambda s: None)
    items = collector.collect_source(source("Sitemap", "https://ex.com/s.xml#synthetic-data"), set())
    assert [i["url"] for i in items] == ["https://ex.com/synthetic-data-report"]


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
