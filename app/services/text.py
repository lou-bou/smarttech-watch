"""Outils de texte communs à la collecte et à l'analyse."""
import re
import unicodedata
from functools import lru_cache

from bs4 import BeautifulSoup


def clean_html(value):
    """Retire les balises et les espaces en trop d'une description de flux."""
    if not value:
        return ""
    if "<" in value or "&" in value:
        value = BeautifulSoup(value, "html.parser").get_text(" ")
    return re.sub(r"\s+", " ", value).strip()


def title_key(title):
    """Clé de comparaison : deux titres qui ne diffèrent que par la casse ou la
    ponctuation (ou par le nom du journal ajouté par Google News) sont des doublons."""
    title = re.sub(r"\s+[-|–]\s+[^-|–]{2,40}$", "", title)
    title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()[:300]


@lru_cache(maxsize=4096)
def word_regex(term):
    """Mot ou expression entière, pluriel accepté.

    La version précédente cherchait une sous-chaîne : "gan" était trouvé dans "organ".
    """
    parts = [re.escape(p) for p in re.split(r"[\s-]+", term.strip().lower())]
    return re.compile(r"(?<!\w)" + r"[\s-]+".join(parts) + r"(?:s|es)?(?!\w)", re.I)


@lru_cache(maxsize=512)
def pattern_regex(pattern):
    return re.compile(r"(?<!\w)(?:" + pattern + r")(?!\w)", re.I)


_ABBREVIATIONS = r"(?<!e\.g\.)(?<!i\.e\.)(?<!et al\.)(?<!\bvs\.)(?<!\bFig\.)(?<!\bDr\.)"


def split_sentences(text):
    parts = re.split(_ABBREVIATIONS + r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9\"'(])", text)
    return [p.strip() for p in parts if len(p.split()) >= 5]
