"""Résumé automatique extractif, sans service externe.

Principe de TextRank : les phrases les plus proches des autres (similarité TF-IDF)
sont les plus représentatives. On y ajoute un léger bonus aux premières phrases et
aux phrases qui annoncent un résultat ou une contribution.
"""
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.services.text import split_sentences

_CONTRIBUTION = re.compile(
    r"\b(we (?:propose|introduce|present|show|find|demonstrate)|results? (?:show|demonstrate)|"
    r"this (?:paper|work|study)|outperform\w*|achiev\w+|launch\w*|announc\w+|releas\w+)\b", re.I)


def _shorten(text, limit=450):
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def summarize(text, max_sentences=2):
    text = (text or "").strip()
    sentences = split_sentences(text)[:60]
    if len(sentences) <= max_sentences:
        return _shorten(" ".join(sentences) or text)

    try:
        matrix = TfidfVectorizer(stop_words="english").fit_transform(sentences)
    except ValueError:  # aucun mot utile
        return " ".join(sentences[:max_sentences])

    similarity = (matrix @ matrix.T).toarray()
    np.fill_diagonal(similarity, 0)
    totals = similarity.sum(axis=1, keepdims=True)
    n = len(sentences)
    transition = np.divide(similarity, totals, out=np.full_like(similarity, 1 / n), where=totals > 0)

    rank = np.full(n, 1 / n)
    for _ in range(50):
        rank = 0.15 / n + 0.85 * transition.T @ rank

    rank = rank / rank.max()
    for i, sentence in enumerate(sentences):
        rank[i] += 0.25 * (1 - i / n) + (0.35 if _CONTRIBUTION.search(sentence) else 0)

    best = sorted(np.argsort(rank)[::-1][:max_sentences])  # ordre du texte d'origine
    return " ".join(sentences[i] for i in best)
