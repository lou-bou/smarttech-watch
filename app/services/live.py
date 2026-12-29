"""Recherche en direct dans les bases scientifiques, et ajout d'un résultat à la veille."""
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from itertools import chain, zip_longest

from flask import current_app
from itsdangerous import BadSignature, URLSafeSerializer

from app import db
from app.models import CRITERIA, Article, Source, now
from app.services import collector
from app.services.pipeline import MAX_AGE, build_classifier
from app.services.text import title_key

log = logging.getLogger(__name__)

PER_BASE = 10
QUICK = {"timeout": 12, "attempts": 1}  # l'utilisateur attend : pas de nouvel essai
LIVE_TYPE = "Recherche en direct"


def _arxiv(words, start, end):
    query = " AND ".join(f"all:{w}" for w in words)
    return collector.read_arxiv({
        "search_query": f"{query} AND submittedDate:[{start:%Y%m%d}0000 TO {end:%Y%m%d}2359]",
        "max_results": PER_BASE, "sortBy": "relevance"}, **QUICK)


def _openalex(words, start, end):
    return collector.read_openalex({
        "filter": f"title_and_abstract.search:{' '.join(words)},"
                  f"from_publication_date:{start},to_publication_date:{end}",
        "per-page": PER_BASE}, **QUICK)


def _europepmc(words, start, end):
    return collector.read_europepmc({
        "query": " AND ".join(f"TITLE_ABS:{w}" for w in words) + f" AND FIRST_PDATE:[{start} TO {end}]",
        "pageSize": PER_BASE}, **QUICK)


# Base interrogée : (fonction, type de la source équivalente, dont on reprend la note)
BASES = {"arXiv": (_arxiv, "arXiv"), "OpenAlex": (_openalex, "OpenAlex"), "Europe PMC": (_europepmc, "EuropePMC")}


def search(text):
    """Interroge les bases en parallèle, sur les deux dernières années.

    Retourne (résultats sans doublon, {base: nombre de résultats, ou None si elle ne répond pas})."""
    words = re.findall(r"\w[\w-]*", text.lower())[:8]
    if not words:
        return [], {}
    end = now().date()

    def ask(base):
        try:
            return [{**item, "base": base} for item in BASES[base][0](words, end - MAX_AGE, end)]
        except Exception as e:  # une base en panne ne bloque pas les autres
            log.warning("Recherche en direct, %s : %s", base, e)
            return None

    with ThreadPoolExecutor(max_workers=len(BASES)) as pool:
        answers = dict(zip(BASES, pool.map(ask, BASES)))

    results, seen = [], set()
    for item in chain(*zip_longest(*(a or [] for a in answers.values()))):  # le meilleur de chaque base d'abord
        key = title_key(item["title"]) if item else ""
        if not key or key in seen or not item["url"].startswith("http"):
            continue
        seen.add(key)
        item["known"] = _known(item)
        item["token"] = _serializer().dumps({**item, "known": None, "published_at": str(item["published_at"] or "")})
        results.append(item)
    return results, {base: None if a is None else len(a) for base, a in answers.items()}


def _serializer():
    """Signe chaque résultat : le navigateur le renvoie tel quel, sans pouvoir le modifier."""
    return URLSafeSerializer(current_app.config["SECRET_KEY"], salt="recherche-en-direct")


def _known(item):
    return Article.query.filter(
        (Article.url == item["url"]) | (Article.title_key == title_key(item["title"][:300]))).first()


def _source(base):
    """Source propre à la recherche en direct ; elle n'est jamais lue par la collecte."""
    source = Source.query.filter_by(url=f"direct:{base}").first()
    if not source:
        twin = Source.query.filter_by(source_type=BASES[base][1]).first()
        source = Source(name=f"{base} : recherche en direct", url=f"direct:{base}", source_type=LIVE_TYPE,
                        is_formal=True, is_active=False, **{c: getattr(twin, c, None) for c in CRITERIA})
        db.session.add(source)
        db.session.flush()
    return source


def add(token):
    """Ajoute un résultat à la veille et l'analyse. Retourne l'article, ou None si le résultat est invalide."""
    try:
        item = _serializer().loads(token)
    except BadSignature:
        return None
    article = _known(item)
    if article:
        return article
    title = item["title"][:300]
    article = Article(title=title, title_key=title_key(title), url=item["url"][:1000],
                      description=item["description"], published_at=collector.iso_date(item["published_at"]),
                      source_id=_source(item["base"]).id)
    classifier = build_classifier([article.text])
    classifier.apply(article, current_app.config["RELEVANCE_THRESHOLD"])
    db.session.add(article)
    db.session.commit()
    return article
