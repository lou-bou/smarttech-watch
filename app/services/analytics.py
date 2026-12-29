"""Statistiques et tendances calculées sur les articles pertinents."""
from collections import Counter
from datetime import datetime

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

from app.models import Article, Theme
from app.services import taxonomy
from app.services.text import pattern_regex

MONTHS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août",
          "sept.", "oct.", "nov.", "déc."]

# Mots trop généraux pour dire quelque chose sur une tendance
_GENERIC = {
    "data", "model", "models", "method", "methods", "using", "based", "paper", "results",
    "approach", "propose", "proposed", "new", "synthetic", "real", "training", "learning",
    "performance", "datasets", "dataset", "show", "generation", "generated", "existing",
    "quality", "high", "used", "use", "different", "task", "tasks", "work", "study", "non",
    "et", "al", "state", "art", "large", "https", "com", "github", "org", "10", "world", "ai",
    "introduce", "present", "demonstrate", "code", "available", "major", "challenge",
    "computationally", "expensive", "significant", "widely", "previous", "extensive",
    "findings", "indicate", "clinically", "relevant", "trained",
}


def last_months(count, today=None):
    today = today or datetime.now()
    year, month = today.year, today.month
    months = []
    for _ in range(count):
        months.append((year, month))
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    return months[::-1]


def month_label(key):
    return f"{MONTHS[key[1] - 1]} {key[0]}"


def monthly_by_theme(articles, themes, count=12, today=None):
    months = last_months(count, today)
    table = {t.id: dict.fromkeys(months, 0) for t in themes}
    for a in articles:
        if a.published_at and a.theme_id in table:
            key = (a.published_at.year, a.published_at.month)
            if key in table[a.theme_id]:
                table[a.theme_id][key] += 1
    return {"labels": [month_label(m) for m in months],
            "series": [{"name": t.name, "values": list(table[t.id].values())} for t in themes]}


def chart_axis(monthly):
    """Totaux mensuels et graduations rondes de l'histogramme empilé."""
    totals = [sum(values) for values in zip(*(s["values"] for s in monthly["series"]))] or [0]
    step = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000, 5000, 20000) if s * 5 >= max(totals))
    ticks = range(0, max(totals) + step, step)
    return {"totals": totals, "ticks": list(ticks), "top": max(ticks[-1], step)}


def count_field(articles, field):
    return Counter(v for a in articles for v in (getattr(a, field) or [])).most_common()


def theme_totals(articles, themes):
    counts = Counter(a.theme_id for a in articles)
    return [(t, counts[t.id]) for t in themes]


def rising_terms(articles, today=None, limit=10):
    """Expressions dont la fréquence augmente : 3 derniers mois contre les 9 précédents."""
    recent_keys, older_keys = set(last_months(3, today)), set(last_months(12, today)[:9])
    recent, older = [], []
    for a in articles:
        if a.published_at and ": nouvelle version" not in a.title:  # notes de version : du bruit
            key = (a.published_at.year, a.published_at.month)
            if key in recent_keys:
                recent.append(a.text)
            elif key in older_keys:
                older.append(a.text)
    if len(recent) < 5 or len(older) < 5:
        return []
    vectorizer = CountVectorizer(stop_words="english", ngram_range=(2, 2), binary=True,
                                 min_df=3, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z-]+\b")
    try:
        matrix = vectorizer.fit_transform(recent + older)
    except ValueError:
        return []
    r = np.asarray(matrix[:len(recent)].sum(axis=0)).ravel()
    o = np.asarray(matrix[len(recent):].sum(axis=0)).ravel()
    rows = []
    for i, term in enumerate(vectorizer.get_feature_names_out()):
        if set(term.split()) & _GENERIC or r[i] < 3:
            continue
        share_recent, share_older = r[i] / len(recent), o[i] / len(older)
        rows.append({"term": term, "recent": int(r[i]), "older": int(o[i]),
                     "share_recent": share_recent, "share_older": share_older,
                     "gain": share_recent - share_older})
    rows = [row for row in rows if row["gain"] > 0]
    return sorted(rows, key=lambda row: -row["gain"])[:limit]


def technology_table(articles):
    """Tableau comparatif des technologies surveillées."""
    rows = []
    for name, info in taxonomy.TECHNOLOGIES.items():
        found = [a for a in articles if name in (a.technologies or [])]
        dated = [a for a in found if a.published_at]
        releases = [a for a in dated if ": nouvelle version" in a.title]
        rows.append({
            "name": name, "type": info["type"], "count": len(found),
            "privacy": sum(bool(a.metrics) for a in found),
            "sectors": [s for s, _ in count_field(found, "sectors")[:2]],
            "latest": max(dated, key=lambda a: a.published_at) if dated else None,
            "release": max(releases, key=lambda a: a.published_at) if releases else None,
        })
    return sorted(rows, key=lambda row: -row["count"])


def share_of_voice(articles):
    """Part de voix : répartition des mentions entre les plateformes suivies.

    On écarte les canaux de chaque plateforme (son blog, ses versions) : seules comptent
    les publications qui parlent d'elle sans venir d'elle."""
    names = [n for n, t in taxonomy.TECHNOLOGIES.items() if t["type"] in ("Plateforme", "Bibliothèque")]
    counts = Counter()
    for a in articles:
        own = {n for n in names if pattern_regex(taxonomy.TECHNOLOGIES[n]["pattern"]).search(a.source.name)}
        counts.update(n for n in a.technologies or [] if n in names and n not in own)
    total = sum(counts.values())
    return [(name, n, n / total) for name, n in counts.most_common()]


def overview(only_validated=False):
    query = Article.query.filter_by(is_relevant=True).filter(Article.status != "rejected")
    if only_validated:
        query = query.filter_by(status="validated")
    articles = query.all()
    themes = Theme.query.order_by(Theme.id).all()
    return {
        "articles": articles, "themes": themes,
        "monthly": monthly_by_theme(articles, themes),
        "by_theme": theme_totals(articles, themes),
        "technologies": technology_table(articles),
        "metrics": count_field(articles, "metrics"),
        "sectors": count_field(articles, "sectors"),
        "voice": share_of_voice(articles),
        "rising": rising_terms(articles),
    }
