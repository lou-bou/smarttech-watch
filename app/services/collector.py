"""Collecte automatisée : flux RSS/Atom, API arXiv et Crossref, scraping de sites."""
import ipaddress
import re
import socket
import time
from datetime import datetime
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import feedparser
import requests
from bs4 import BeautifulSoup

from app.services.text import clean_html, clean_release_notes

USER_AGENT = "SmartTechWatch/2.0 (projet universitaire de veille)"
TIMEOUT = 30
MAX_ITEMS = 100
MAX_ARXIV = 300  # assez pour couvrir environ un an de publications
MAX_PAGES = 12  # nouvelles pages lues par site et par collecte


class CollectError(Exception):
    """Erreur affichable à l'utilisateur."""


def check_public_url(url):
    """Refuse les adresses internes : l'URL d'une source est saisie par un utilisateur."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise CollectError("L'adresse doit commencer par http:// ou https://")
    try:
        infos = socket.getaddrinfo(parts.hostname, None)
    except socket.gaierror:
        raise CollectError(f"Site introuvable : {parts.hostname}")
    for info in infos:
        if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
            raise CollectError("Adresse interne refusée")


def fetch(url, **kwargs):
    for attempt in range(3):
        check_public_url(url)
        response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT,
                                allow_redirects=False, **kwargs)
        hops = 0
        while response.is_redirect and hops < 5:
            target = urljoin(response.url, response.headers["Location"])
            check_public_url(target)
            response = requests.get(target, headers={"User-Agent": USER_AGENT},
                                    timeout=TIMEOUT, allow_redirects=False)
            hops += 1
        if response.status_code in (429, 503) and attempt < 2:
            time.sleep(5 * (attempt + 1))
            continue
        response.raise_for_status()
        return response


def fetch_html(url):
    response = fetch(url)
    if "charset" not in response.headers.get("Content-Type", "").lower():
        response.encoding = "utf-8"  # sinon requests suppose latin-1 et abîme les accents
    return response.text


def _date(entry):
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime(*parsed[:6]) if parsed else None


def _entries(content, limit=MAX_ITEMS):
    feed = feedparser.parse(content)
    if feed.bozo and not feed.entries:
        raise CollectError("Flux illisible")
    return feed.entries[:limit]


def collect_rss(source, _known):
    is_github = "github.com/" in source.url
    project = source.name.split(":")[-1].strip()
    for entry in _entries(fetch(source.url).content):
        title = clean_html(entry.get("title"))
        body = entry.get("content", [{}])[0].get("value") or entry.get("summary")
        description = clean_html(body)
        if is_github:  # une version s'appelle souvent juste "v1.2.0"
            title = f"{project} : nouvelle version {title}"
            description = clean_release_notes(description)
        if "news.google.com" in source.url:
            description = ""  # Google News ne répète que le titre
        yield {"title": title, "url": entry.get("link", ""), "description": description[:5000],
               "published_at": _date(entry)}


def collect_arxiv(source, _known):
    response = fetch("https://export.arxiv.org/api/query", params={
        "search_query": source.url, "start": 0, "max_results": MAX_ARXIV,
        "sortBy": "submittedDate", "sortOrder": "descending"})
    for entry in _entries(response.content, MAX_ARXIV):
        yield {"title": clean_html(entry.get("title")), "url": entry.get("link", ""),
               "description": clean_html(entry.get("summary")), "published_at": _date(entry)}


def collect_crossref(source, _known):
    items = fetch("https://api.crossref.org/works", params={
        "query": source.url, "rows": 60, "sort": "relevance",
        "filter": f"from-pub-date:{datetime.now().year - 1},type:journal-article",
        "select": "title,URL,abstract,issued"}).json()["message"]["items"]
    for item in items:
        parts = (item.get("issued", {}).get("date-parts") or [[None]])[0]
        published = None
        if parts and parts[0]:
            published = datetime(parts[0], *(parts[1:] + [1, 1])[:2])
            if published > datetime.now():  # numéro daté dans le futur par l'éditeur
                published = None
        yield {"title": clean_html((item.get("title") or [""])[0]), "url": item.get("URL", ""),
               "description": re.sub(r"^Abstract\s+", "", clean_html(item.get("abstract"))),
               "published_at": published}


def _robots(url):
    parts = urlparse(url)
    robots = RobotFileParser()
    try:
        robots.parse(fetch(f"{parts.scheme}://{parts.netloc}/robots.txt").text.splitlines())
    except (requests.RequestException, CollectError):
        robots.parse([])  # pas de robots.txt : aucune interdiction
    return robots


def find_article_links(html, base_url):
    """Liens d'articles d'une page de blog : même site, sous le chemin de la page."""
    base = urlparse(base_url)
    root = base.path.rstrip("/") + "/"
    links = []
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        url = urljoin(base_url, a["href"]).split("#")[0].split("?")[0]
        parts = urlparse(url)
        slug = parts.path[len(root):].strip("/")
        if (parts.netloc != base.netloc or not parts.path.startswith(root)
                or "/" in slug or slug.count("-") < 2):  # exclut catégories et pagination
            continue
        if url not in links:
            links.append(url)
    return links


def parse_page(html):
    soup = BeautifulSoup(html, "html.parser")

    def meta(*names):
        for name in names:
            tag = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
            if tag and tag.get("content"):
                return tag["content"].strip()
        return ""

    heading = soup.find("h1")
    title = clean_html(heading.get_text(" ") if heading else "") or meta("og:title")
    raw_date = meta("article:published_time", "date")
    if not raw_date:
        tag = soup.find("time")
        raw_date = (tag.get("datetime") or tag.get_text()) if tag else ""
    if not raw_date:
        found = re.search(r'"datePublished"\s*:\s*"([^"]+)"', html)
        raw_date = found.group(1) if found else ""
    published = None
    for fmt, size in (("%Y-%m-%d", 10), ("%B %d, %Y", 40), ("%b %d, %Y", 40)):
        try:
            published = datetime.strptime(raw_date.strip()[:size], fmt)
            break
        except ValueError:
            continue

    body = soup.find("article") or soup.find("main") or soup
    paragraphs = [clean_html(p.get_text(" ")) for p in body.find_all("p")]
    content = " ".join(p for p in paragraphs if len(p.split()) > 8)[:8000]
    return {"title": title, "description": clean_html(meta("og:description", "description")),
            "content": content, "published_at": published}


def collect_website(source, known):
    robots = _robots(source.url)
    if not robots.can_fetch(USER_AGENT, source.url):
        raise CollectError("Collecte interdite par le robots.txt du site")
    links = find_article_links(fetch_html(source.url), source.url)
    if not links:
        raise CollectError("Aucun lien d'article trouvé sur cette page")
    fresh = [u for u in links if u not in known and robots.can_fetch(USER_AGENT, u)]
    for url in fresh[:MAX_PAGES]:
        time.sleep(0.5)  # politesse envers le site
        try:
            yield {"url": url, **parse_page(fetch_html(url))}
        except requests.RequestException:
            continue


COLLECTORS = {"RSS": collect_rss, "arXiv": collect_arxiv,
              "Crossref": collect_crossref, "Website": collect_website}


def collect_source(source, known_urls):
    """Retourne les éléments trouvés pour une source, sous forme de dictionnaires."""
    return list(COLLECTORS[source.source_type](source, known_urls))
