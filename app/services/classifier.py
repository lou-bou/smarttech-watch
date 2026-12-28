"""Filtrage (pertinence) et classification par thème.

Score de pertinence, entre 0 et 1 :
  - 70 % : mots-clés pondérés trouvés dans le titre (comptés double) et le texte ;
  - 30 % : similarité TF-IDF avec le profil du sujet.
Un article sans aucun terme central du sujet est plafonné à 0,30, et une mention unique
hors du titre à 0,39 : les deux sont filtrés. Un terme central dans le titre garantit 0,50.
Quand le spécialiste a assez validé et rejeté d'articles, une régression logistique
apprend de ses décisions et compte pour 40 % du score.
"""
import math

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import make_pipeline

from app.services import taxonomy
from app.services.summarizer import summarize
from app.services.text import pattern_regex, word_regex

SPECIFIC_BONUS = 1.5
MIN_FEEDBACK = 20  # validations ET rejets nécessaires avant d'utiliser le modèle appris


def find_terms(text, patterns):
    return [name for name, pattern in patterns.items() if pattern_regex(pattern).search(text)]


def find_technologies(text):
    return [name for name, t in taxonomy.TECHNOLOGIES.items()
            if pattern_regex(t["pattern"]).search(text)]


def core_hits(title, text):
    """(dans le titre ?, nombre d'occurrences) des termes centraux du sujet."""
    patterns = [pattern_regex(p) for p in taxonomy.CORE_PATTERNS]
    patterns += [pattern_regex(t["pattern"]) for t in taxonomy.TECHNOLOGIES.values() if t["strong"]]
    in_title = any(p.search(title) for p in patterns)
    return in_title, sum(len(p.findall(text)) for p in patterns)


class Classifier:
    def __init__(self, themes, corpus=(), feedback=()):
        """themes : objets Theme ; corpus : textes connus (pour l'IDF) ;
        feedback : couples (texte, 1 si validé / 0 si rejeté)."""
        self.themes = [(t.id, t.name, [(k.word, k.weight) for k in t.keywords]) for t in themes]
        self.general = {t.id for t in themes if t.name == taxonomy.GENERAL_THEME}
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2),
                                          sublinear_tf=True, max_features=30000)
        self.vectorizer.fit([taxonomy.SUBJECT_PROFILE, *corpus])
        self.profile = self.vectorizer.transform([taxonomy.SUBJECT_PROFILE])
        self.model = self._learn(feedback)

    @staticmethod
    def _learn(feedback):
        labels = [y for _, y in feedback]
        if labels.count(1) < MIN_FEEDBACK or labels.count(0) < MIN_FEEDBACK:
            return None
        model = make_pipeline(
            TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True),
            LogisticRegression(class_weight="balanced", max_iter=1000),
        )
        return model.fit([x for x, _ in feedback], labels)

    def theme_scores(self, title, text):
        """Score et mots-clés trouvés pour chaque thème."""
        scores, matched = {}, {}
        for theme_id, _name, keywords in self.themes:
            total, words = 0.0, []
            for word, weight in keywords:
                regex = word_regex(word)
                count = len(regex.findall(text))
                if count:
                    total += weight * (1 + math.log(count)) + (weight if regex.search(title) else 0)
                    words.append(word)
            scores[theme_id], matched[theme_id] = total, words
        return scores, matched

    def choose_theme(self, scores):
        """Thème au meilleur score. Presque tous les articles parlent de génération : ce thème
        général ne l'emporte que s'il dépasse nettement le meilleur thème précis."""
        if not scores:
            return None
        def weighted(theme_id):
            return scores[theme_id] * (1 if theme_id in self.general else SPECIFIC_BONUS)
        return max(scores, key=weighted)

    def relevance(self, title, text, keyword_total):
        in_title, hits = core_hits(title, text)
        keyword_part = 1 - math.exp(-keyword_total / 12)
        cosine = float(cosine_similarity(self.vectorizer.transform([text]), self.profile)[0, 0])
        score = 0.7 * keyword_part + 0.3 * min(1.0, cosine / 0.25)
        if in_title:
            score += 0.15
        if self.model is not None:
            score = 0.6 * score + 0.4 * float(self.model.predict_proba([text])[0, 1])
        if hits == 0:
            score = min(score, 0.30)
        elif in_title:
            score = max(score, 0.50)  # titre explicite : un titre de presse seul suffit
        elif hits == 1:
            score = min(score, 0.39)  # simple mention en passant
        return round(max(0.0, min(1.0, score)), 3)

    def apply(self, article, threshold):
        """Analyse complète d'un article ; ne touche ni au statut ni au thème corrigé à la main."""
        title, text = article.title or "", article.text
        scores, matched = self.theme_scores(title, text)
        article.relevance = self.relevance(title, text, sum(scores.values()))
        article.is_relevant = article.relevance >= threshold

        best = self.choose_theme(scores)
        if not article.theme_locked:
            article.theme_id = best if article.is_relevant else None
        article.matched = sorted({w for words in matched.values() for w in words})
        article.technologies = find_technologies(text)
        article.metrics = find_terms(text, taxonomy.METRICS)
        article.sectors = find_terms(text, taxonomy.SECTORS)
        article.summary = summarize(article.content or article.description) or None
