"""Collecte automatisée : flux RSS/Atom, API publiques, plans de site et scraping."""
import ipaddress
import re
import socket
import time
from datetime import datetime, timedelta
from html import unescape
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import feedparser
import requests
from bs4 import BeautifulSoup

from app.services.text import clean_html, clean_release_notes, is_maintenance

USER_AGENT = "VeilleDonneesSynthetiques/3.0 (projet universitaire de veille)"
TIMEOUT = 30
MAX_ITEMS = 100
MAX_ARXIV = 300  # assez pour couvrir environ un an de publications
MAX_PAGES = 12  # nouvelles pages lues par site et par collecte
MAX_PATENTS = 25  # résumés de brevets lus par collecte
HISTORY_DAYS = 365  # profondeur des recherches par date
PATENT_WEEKS = 26

# Titres de brevets qui parlent d'images ou de signaux, loin des données structurées
PATENT_EXCLUDED = ("image|visual|video|radiolog|speech|voice|asr|pose|keypoint|radar|sensor|"
                   "spectral|navigation|surveillance")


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


def fetch(url, accept="*/*", timeout=TIMEOUT, attempts=3, **kwargs):
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    for attempt in range(attempts):
        check_public_url(url)
        response = requests.get(url, headers=headers, timeout=timeout,
                                allow_redirects=False, **kwargs)
        hops = 0
        while response.is_redirect and hops < 5:
            target = urljoin(response.url, response.headers["Location"])
            check_public_url(target)
            response = requests.get(target, headers=headers, timeout=timeout, allow_redirects=False)
            hops += 1
        if response.status_code in (429, 503) and attempt < attempts - 1:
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
    for entry in _entries(fetch(source.url).content):
        body = entry.get("content", [{}])[0].get("value") or entry.get("summary")
        description = clean_html(body)
        if "news.google.com" in source.url:
            description = ""  # Google News ne répète que le titre
        yield {"title": clean_html(entry.get("title")), "url": entry.get("link", ""),
               "description": description[:5000], "published_at": _date(entry)}


def iso_date(value):
    """Date ISO, avec ou sans heure ; None si elle est absente, illisible ou dans le futur."""
    try:
        parsed = datetime.fromisoformat((value or "")[:10])
    except ValueError:
        return None
    return parsed if parsed <= datetime.now() else None


def collect_github(source, _known):
    """Versions publiées d'un projet, sans les préversions ni la simple maintenance."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", source.url):
        raise CollectError("Indiquez le projet sous la forme propriétaire/projet")
    project = source.name.split(":")[-1].strip()
    for release in fetch(f"https://api.github.com/repos/{source.url}/releases", params={"per_page": 30}).json():
        name, body = release.get("name") or release["tag_name"], release.get("body") or ""
        if (release["draft"] or release["prerelease"] or is_maintenance(body)
                or re.search(r"\d[.-]?(?:rc|dev|alpha|beta|a|b)\d*$", release["tag_name"], re.I)):
            continue
        yield {"title": f"{project} : nouvelle version {name}", "url": release["html_url"],
               "description": clean_release_notes(body)[:5000], "published_at": iso_date(release["published_at"])}


def collect_arxiv(source, _known):
    return read_arxiv({"search_query": source.url, "start": 0, "max_results": MAX_ARXIV,
                       "sortBy": "submittedDate", "sortOrder": "descending"})


def read_arxiv(params, **options):
    response = fetch("https://export.arxiv.org/api/query", params=params, **options)
    for entry in _entries(response.content, MAX_ARXIV):
        yield {"title": clean_html(entry.get("title")), "url": entry.get("link", ""),
               "description": clean_html(entry.get("summary")), "published_at": _date(entry)}


def collect_crossref(source, _known):
    items = fetch("https://api.crossref.org/works", params={
        "query.title": source.url, "rows": 60, "sort": "relevance",
        "filter": f"from-pub-date:{datetime.now().year - 1},type:journal-article,has-abstract:1",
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


def collect_openalex(source, _known):
    today = datetime.now().date()
    return read_openalex({
        "filter": f"title_and_abstract.search:{source.url.replace(',', ' ')},"
                  f"from_publication_date:{today - timedelta(days=HISTORY_DAYS)},to_publication_date:{today},"
                  "type:article,primary_location.source.type:journal|conference",
        "sort": "publication_date:desc", "per-page": 100})


def read_openalex(params, **options):
    fields = "id,doi,title,publication_date,abstract_inverted_index"
    items = fetch("https://api.openalex.org/works", params={**params, "select": fields}, **options).json()["results"]
    for item in items:
        # OpenAlex fournit le résumé sous forme d'index {mot: [positions]}
        words = {i: w for w, places in (item["abstract_inverted_index"] or {}).items() for i in places}
        abstract = clean_html(" ".join(words[i] for i in sorted(words)))
        yield {"title": clean_html(item["title"]), "url": item["doi"] or item["id"],
               "description": re.sub(r"^Abstract\s+", "", abstract)[:5000],
               "published_at": iso_date(item["publication_date"])}


def collect_europepmc(source, _known):
    today = datetime.now().date()
    return read_europepmc({
        "query": f"({source.url}) AND FIRST_PDATE:[{today - timedelta(days=HISTORY_DAYS)} TO {today}] sort_date:y",
        "pageSize": 100})


def read_europepmc(params, **options):
    items = fetch("https://www.ebi.ac.uk/europepmc/webservices/rest/search", params={
        **params, "format": "json", "resultType": "core"}, **options).json()["resultList"]["result"]
    for item in items:
        url = (f"https://doi.org/{item['doi']}" if item.get("doi")
               else f"https://europepmc.org/article/{item['source']}/{item['id']}")
        yield {"title": clean_html(item.get("title")).rstrip("."), "url": url,
               "description": re.sub(r"^Abstract\s+", "", clean_html(item.get("abstractText")))[:5000],
               "published_at": iso_date(item.get("firstPublicationDate"))}


def collect_hackernews(source, _known):
    hits = fetch("https://hn.algolia.com/api/v1/search_by_date", params={
        "query": source.url, "tags": "story", "hitsPerPage": 50,
        "restrictSearchableAttributes": "title"}).json()["hits"]
    for hit in hits:
        discussion = f"https://news.ycombinator.com/item?id={hit['objectID']}"
        yield {"title": clean_html(hit["title"]), "url": hit.get("url") or discussion,
               "description": clean_html(hit.get("story_text"))[:5000], "published_at": iso_date(hit["created_at"])}


def _patent_query(expression, today=None):
    """Requête SPARQL. L'OEB publie le mercredi : la liste des dates évite une recherche trop lente."""
    if re.search(r'["\\{}\n]', expression):
        raise CollectError("Expression refusée : guillemets, accolades et barres inverses interdits")
    today = today or datetime.now().date()
    wednesday = today - timedelta(days=(today.weekday() - 2) % 7)
    days = " ".join(f'"{wednesday - timedelta(weeks=i)}"^^xsd:date' for i in range(PATENT_WEEKS))
    return f"""PREFIX patent: <http://data.epo.org/linked-data/def/patent/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?p ?t ?d WHERE {{ VALUES ?d {{ {days} }}
  ?p patent:publicationDate ?d ;
     patent:publicationAuthority <http://data.epo.org/linked-data/id/st3/EP> ;
     patent:titleOfInvention ?t .
  FILTER(LANG(?t)="en")
  FILTER(REGEX(STR(?t),"{expression}","i"))
  FILTER(!REGEX(STR(?t),"{PATENT_EXCLUDED}","i")) }} ORDER BY DESC(?d) LIMIT 100"""


def collect_epo(source, known):
    response = fetch("https://data.epo.org/linked-data/query", params={"query": _patent_query(source.url)},
                     accept="application/sparql-results+json")
    read = 0
    for row in response.json()["results"]["bindings"]:
        found = re.search(r"/publication/EP/(\d+)/(\w+)/", row["p"]["value"])
        if not found:
            continue
        url = f"https://patents.google.com/patent/EP{found[1]}{found[2]}/en"
        if url in known or read >= MAX_PATENTS:
            continue
        read += 1
        abstract = ""  # l'OEB ne donne que le titre : le résumé vient de la page publique du brevet
        try:
            time.sleep(1)
            tag = BeautifulSoup(fetch_html(url), "html.parser").find("meta", attrs={"name": "DC.description"})
            abstract = clean_html(tag.get("content")) if tag else ""
        except requests.RequestException:
            pass  # page pas encore en ligne : le titre suffit
        yield {"title": f"Brevet : {row['t']['value'].strip().capitalize()}", "url": url,
               "description": abstract[:5000], "published_at": iso_date(row["d"]["value"])}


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


def _read_pages(urls, known, robots):
    fresh = [u for u in urls if u not in known and robots.can_fetch(USER_AGENT, u)]
    for url in fresh[:MAX_PAGES]:
        time.sleep(0.5)  # politesse envers le site
        try:
            yield {"url": url, **parse_page(fetch_html(url))}
        except requests.RequestException:
            continue


def collect_website(source, known):
    robots = _robots(source.url)
    if not robots.can_fetch(USER_AGENT, source.url):
        raise CollectError("Collecte interdite par le robots.txt du site")
    links = find_article_links(fetch_html(source.url), source.url)
    if not links:
        raise CollectError("Aucun lien d'article trouvé sur cette page")
    yield from _read_pages(links, known, robots)


_LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def collect_sitemap(source, known):
    """Pages d'un plan de site dont l'adresse contient le mot donné après « # »."""
    address, _, word = source.url.partition("#")
    if not word:
        raise CollectError("Ajoutez #mot à la fin de l'adresse du plan de site")
    robots = _robots(address)
    if not robots.can_fetch(USER_AGENT, address):
        raise CollectError("Collecte interdite par le robots.txt du site")
    host, content = urlparse(address).hostname, fetch(address).text
    links = _LOC.findall(content)
    if "<sitemapindex" in content:  # le plan est découpé en plusieurs fichiers
        links = [u for part in links[:10] if urlparse(part).hostname == host
                 for u in _LOC.findall(fetch(unescape(part)).text)]
    yield from _read_pages([u for u in links if word in u and urlparse(u).hostname == host
                            and not u.lower().endswith(".pdf")], known, robots)


COLLECTORS = {"RSS": collect_rss, "arXiv": collect_arxiv, "Crossref": collect_crossref,
              "OpenAlex": collect_openalex, "EuropePMC": collect_europepmc,
              "HackerNews": collect_hackernews, "GitHub": collect_github, "EPO": collect_epo,
              "Website": collect_website, "Sitemap": collect_sitemap}


def collect_source(source, known_urls):
    """Retourne les éléments trouvés pour une source, sous forme de dictionnaires."""
    return list(COLLECTORS[source.source_type](source, known_urls))
