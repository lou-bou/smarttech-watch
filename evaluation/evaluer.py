"""Mesure la qualité du filtrage sur un échantillon annoté à la main.

Usage : python evaluation/evaluer.py
echantillon.csv a servi à régler les mots-clés. echantillon_2.csv contient 60 articles tirés au
sort après ces réglages : c'est la mesure la plus honnête.
Compare la méthode actuelle à celle du premier prototype (recherche de sous-chaînes).
"""
import csv
import os
import sys
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app.services import taxonomy  # noqa: E402
from app.services.classifier import Classifier  # noqa: E402
from config import Config  # noqa: E402

PROTOTYPE = [
    "synthetic data", "synthetic dataset", "synthetic datasets", "artificial data", "generated data",
    "data generation", "synthetic information", "tabular data", "gretel", "mostly ai", "ydata",
    "synthetic population", "synthetic records", "data augmentation", "image augmentation",
    "text augmentation", "data enrichment", "diffusion model", "diffusion models", "generative model",
    "generative models", "gan", "generative adversarial", "machine learning", "deep learning",
    "neural network", "training dataset", "data privacy", "privacy protection", "personal data",
    "data protection", "anonymization", "anonymisation", "re-identification", "data security",
    "data quality", "privacy risk", "data breach", "data breaches"]


def scores(truth, predicted):
    tp = sum(t and p for t, p in zip(truth, predicted))
    fp = sum(p and not t for t, p in zip(truth, predicted))
    fn = sum(t and not p for t, p in zip(truth, predicted))
    precision, recall = tp / (tp + fp), tp / (tp + fn)
    return {"precision": precision, "rappel": recall,
            "f1": 2 * precision * recall / (precision + recall), "fp": fp, "fn": fn}


def evaluate(verbose=False, sample="echantillon.csv"):
    with open(os.path.join(ROOT, "evaluation", sample), encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    themes = [SimpleNamespace(id=n, name=n, keywords=[SimpleNamespace(word=w, weight=p)
              for w, p in t["keywords"].items()]) for n, t in taxonomy.THEMES.items()]
    classifier = Classifier(themes, [r["titre"] + " " + r["texte"] for r in rows])

    truth, new, old, theme_ok, theme_total = [], [], [], 0, 0
    for r in rows:
        text = r["titre"] + " " + r["texte"]
        article = SimpleNamespace(title=r["titre"], text=text, description=r["texte"], content="",
                                  theme_locked=False, theme_id=None)
        classifier.apply(article, Config.RELEVANCE_THRESHOLD)
        expected = r["dans_le_sujet"] == "1"
        truth.append(expected)
        new.append(article.is_relevant)
        old.append(any(k in text.lower() for k in PROTOTYPE))
        if expected and article.is_relevant:
            theme_total += 1
            theme_ok += article.theme_id == r["theme"]
        if verbose and expected != article.is_relevant:
            print(f"  {'manqué ' if expected else 'en trop'} {article.relevance:.2f} {r['titre'][:95]}")
        if verbose and expected and article.is_relevant and article.theme_id != r["theme"]:
            print(f"  thème {article.theme_id[:14]} au lieu de {r['theme'][:14]} : {r['titre'][:75]}")
    return {"n": len(rows), "positifs": sum(truth), "actuel": scores(truth, new),
            "prototype": scores(truth, old), "theme": (theme_ok, theme_total)}


if __name__ == "__main__":
    for sample in ("echantillon.csv", "echantillon_2.csv"):
        result = evaluate("-v" in sys.argv, sample)
        print(f"\n{sample} : {result['n']} articles annotés, dont {result['positifs']} dans le sujet")
        for name in ("prototype", "actuel"):
            s = result[name]
            print(f"{name:10} précision {s['precision']:.0%}  rappel {s['rappel']:.0%}  F1 {s['f1']:.0%}"
                  f"  ({s['fp']} en trop, {s['fn']} manqués)")
        ok, total = result["theme"]
        print(f"thème correct : {ok}/{total} ({ok / total:.0%})")
