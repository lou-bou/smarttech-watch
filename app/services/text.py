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
    for symbol, char in (("varepsilon", "ε"), ("epsilon", "ε"), ("delta", "δ"), ("sigma", "σ")):
        value = value.replace("\\" + symbol, char)
    value = re.sub(r"\$([^$\s][^$]{0,30})\$", r"\1", value)  # formules LaTeX courtes d'arXiv
    return re.sub(r"\s+", " ", value).strip()


def clean_release_notes(value):
    """Retire d'une note de version les auteurs, numéros et mises à jour automatiques."""
    value = re.sub(r"<!--.*?-->", "", value, flags=re.S)
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)          # liens Markdown
    value = re.sub(r"https?://\S+/(?:pull|issues)/(\d+)", r"#\1", value)
    value = re.sub(r"(?m)^\s*(?:#+|[*-])\s+", "", value)            # titres et puces Markdown
    value = clean_html(re.sub(r"[`]|\*\*", "", value))
    value = re.sub(r"\s*(?:-\s*Issue\s*)?#\d+", "", value)
    value = re.sub(r"\s*by @[\w-]+(?:\s*\[bot\])?(?:\s+in\b)?", " ·", value)
    value = re.sub(r"(?:build|chore)\(deps[\w-]*\):[^·]*·", "", value)
    value = re.sub(r"New Contributors.*|Full Changelog.*|Co-authored-by.*|GitOrigin-RevId.*", "", value)
    return re.sub(r"(?:\s*·)+\s*$", "", re.sub(r"\s+", " ", value)).strip()


_CHORE = re.compile(r"(?:build|chore|ci|docs?|tests?|style|refactor|release)(?:\([^)]*\))?!?:|bump |"
                    r".*\bmade their first contribution\b|\**full changelog", re.I)


def is_maintenance(notes):
    """Vrai si une note de version ne contient que de l'entretien (dépendances, tests, documentation)."""
    changes, in_maintenance = [], False
    for line in notes.splitlines():
        line = line.strip()
        if line.startswith("#"):
            in_maintenance = "maintenance" in line.lower() or "new contributors" in line.lower()
        elif re.match(r"[*-]\s+", line):
            changes.append(in_maintenance or bool(_CHORE.match(re.sub(r"^[*-]\s+", "", line))))
    return bool(changes) and all(changes)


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
