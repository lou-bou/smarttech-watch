"""Chaîne complète : collecte, filtrage, classification, résumé, alertes."""
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from types import SimpleNamespace
from urllib.parse import urlparse

from flask import current_app

from app import db
from app.models import Article, CollectionRun, Source, Theme, now
from app.services import collector
from app.services.alerting import create_alerts
from app.services.classifier import Classifier
from app.services.text import title_key

MAX_AGE = timedelta(days=730)  # la veille porte sur les deux dernières années

log = logging.getLogger(__name__)


def build_classifier(extra_texts=()):
    articles = Article.query.all()
    corpus = [a.text for a in articles] + list(extra_texts)
    feedback = [(a.text, int(a.status == "validated")) for a in articles if a.status != "pending"]
    return Classifier(Theme.query.all(), corpus, feedback)


def classify_all():
    """Réanalyse toute la base, par exemple après un changement de mots-clés."""
    classifier = build_classifier()
    threshold = current_app.config["RELEVANCE_THRESHOLD"]
    articles = Article.query.all()
    for article in articles:
        classifier.apply(article, threshold)
    db.session.commit()
    relevant = sum(a.is_relevant for a in articles)
    return {"total": len(articles), "relevant": relevant,
            "filtered": len(articles) - relevant, "learned": classifier.model is not None}


def _host(source):
    if source.source_type not in ("RSS", "Website", "Sitemap"):
        return source.source_type
    return urlparse(source.url).hostname


def fetch_all(sources, known_urls):
    """Lit les sources en parallèle, mais une seule à la fois par site.

    Retourne {id de la source: (éléments, message d'erreur ou None)}."""
    groups = {}
    for s in sources:  # copies simples : les objets de la base ne changent pas de thread
        copy = SimpleNamespace(id=s.id, name=s.name, url=s.url, source_type=s.source_type)
        groups.setdefault(_host(copy), []).append(copy)
    known_urls = frozenset(known_urls)

    def read_group(group):
        results = {}
        for i, source in enumerate(group):
            if i:
                time.sleep(3 if source.source_type == "arXiv" else 1)  # délai demandé par arXiv
            try:
                results[source.id] = (collector.collect_source(source, known_urls), None)
            except Exception as e:  # une source en panne ne bloque jamais les autres
                log.warning("Source %s : %s", source.name, e)
                reason = str(e) if isinstance(e, collector.CollectError) else type(e).__name__
                results[source.id] = ([], reason[:300])
        return results

    merged = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for results in pool.map(read_group, groups.values()):
            merged.update(results)
    return merged


def run_collection(trigger="manuel", run_id=None):
    run = db.session.get(CollectionRun, run_id) if run_id else CollectionRun(trigger=trigger)
    db.session.add(run)
    db.session.commit()

    new_articles, errors = [], []
    try:
        known_urls = {u for (u,) in db.session.query(Article.url)}
        known_titles = {t for (t,) in db.session.query(Article.title_key)}

        sources = Source.query.filter_by(is_active=True).order_by(Source.id).all()
        if run.trigger == "planifié":  # la collecte manuelle, elle, lit tout
            sources = [s for s in sources if s.is_due()]
        results = fetch_all(sources, known_urls)
        oldest = now() - MAX_AGE
        for source in sources:
            items, reason = results[source.id]
            source.last_error = reason
            if reason:
                errors.append(f"{source.name} : {reason}"[:300])
            source.last_checked = now()

            for item in items:
                title, url = item["title"].strip()[:300], item["url"].strip()
                key = title_key(title)
                if not key or not url or len(url) > 1000 or url in known_urls or key in known_titles:
                    continue
                if item.get("published_at") and item["published_at"] < oldest:
                    continue  # archive : un nouveau flux peut remonter à plusieurs années
                known_urls.add(url)
                known_titles.add(key)
                article = Article(title=title, title_key=key, url=url, source_id=source.id,
                                  description=item.get("description"), content=item.get("content"),
                                  published_at=item.get("published_at"))
                db.session.add(article)
                new_articles.append(article)
            db.session.commit()

        if new_articles:
            classifier = build_classifier()
            for article in new_articles:
                classifier.apply(article, current_app.config["RELEVANCE_THRESHOLD"])
            db.session.commit()

        run.new_articles = len(new_articles)
        run.relevant_articles = sum(a.is_relevant for a in new_articles)
        run.alerts_created = create_alerts([a for a in new_articles if a.is_relevant])
    except Exception:
        db.session.rollback()
        log.exception("Collecte interrompue")
        errors.append("Collecte interrompue par une erreur interne (voir le journal)")
    finally:
        run.errors = errors
        run.finished_at = now()
        db.session.commit()
    return run
