"""Tests unitaires : texte, résumé, filtrage, classification, tendances."""
from datetime import datetime

import pytest

from app.models import Theme
from app.services.analytics import last_months, monthly_by_theme, rising_terms, technology_table
from app.services.classifier import MIN_FEEDBACK, Classifier, find_technologies, find_terms
from app.services.summarizer import summarize
from app.services.taxonomy import METRICS, SECTORS
from app.services.text import clean_html, split_sentences, title_key, word_regex


def test_mot_entier_uniquement():
    assert not word_regex("gan").search("an organ and an elegant method")  # bug du prototype
    assert word_regex("gan").search("a GAN for tables")
    assert word_regex("gan").search("two GANs")
    assert word_regex("re-identification").search("Re identification risk")


def test_nettoyage_html():
    assert clean_html("<p>Synthetic&nbsp;<b>data</b></p>\n ok") == "Synthetic data ok"
    assert clean_html(None) == ""


def test_doublons_de_titre():
    assert title_key("Synthetic Data: a Survey - Nature") == title_key("synthetic data, a survey")
    assert title_key("Synthetic data A") != title_key("Synthetic data B")


def test_phrases_et_abreviations():
    text = "We compare models, e.g. CTGAN and others here. The results are clearly better overall."
    assert len(split_sentences(text)) == 2


def test_resume_extractif():
    text = ("Hospitals hold sensitive patient records today. "
            "We propose a synthetic data generator for patient records. "
            "The weather was pleasant during the whole project. "
            "Results show the synthetic patient records preserve data utility and privacy. "
            "Coffee was served every morning in the laboratory.")
    summary = summarize(text)
    assert "We propose" in summary and "Results show" in summary
    assert "Coffee" not in summary
    assert all(s in text for s in split_sentences(summary))
    assert summarize("") == ""


def test_detection_technologies_metriques_secteurs():
    text = "Gretel and MOSTLY AI compared with CTGAN: membership inference risk on hospital and bank data"
    assert {"Gretel", "MOSTLY AI", "CTGAN / TVAE"} <= set(find_technologies(text))
    assert find_terms(text, METRICS) == ["Inférence d'appartenance"]
    assert set(find_terms(text, SECTORS)) == {"Santé", "Banque et finance"}


@pytest.mark.parametrize("title,description,theme", [
    ("Membership inference attacks on synthetic data",
     "We measure re-identification risk and privacy leakage.", "Fidélité et vie privée"),
    ("Synthetic patient records for hospitals",
     "Synthetic medical data for clinical healthcare research.", "Cas d'usage sectoriels"),
    ("A new data augmentation method", "Oversampling and mixup for imbalanced data.", "Data Augmentation"),
    ("Tabular diffusion for synthetic tabular data", "A scalable synthetic data generator, faster than CTGAN.",
     "Génération à grande échelle"),
])
def test_classification(make_article, title, description, theme):
    article = make_article(title, description=description)
    Classifier(Theme.query.all()).apply(article, 0.4)
    assert article.is_relevant
    assert Theme.query.filter_by(id=article.theme_id).one().name == theme


@pytest.mark.parametrize("title,description", [
    ("Organ transplant robots in hospitals", "An elegant machine learning approach for patients and privacy."),
    ("Phone maker faces privacy fine", "The bank and insurance sectors watch personal data rules."),
    ("Image recognition with transformers", "Large deep learning model. We also use data augmentation."),
])
def test_hors_sujet_filtre(make_article, title, description):
    article = make_article(title, description=description)
    Classifier(Theme.query.all()).apply(article, 0.4)
    assert not article.is_relevant and article.theme_id is None


def test_theme_corrige_a_la_main_conserve(make_article):
    theme = Theme.query.filter_by(name="Cas d'usage sectoriels").one()
    article = make_article("A new data augmentation method", theme_id=theme.id, theme_locked=True)
    Classifier(Theme.query.all()).apply(article, 0.4)
    assert article.theme_id == theme.id


def test_apprentissage_sur_les_validations(app):
    good = [(f"synthetic data for tables number {i}", 1) for i in range(MIN_FEEDBACK)]
    bad = [(f"synthetic data for robots number {i}", 0) for i in range(MIN_FEEDBACK)]
    assert Classifier(Theme.query.all(), feedback=good + bad[:-1]).model is None
    learned = Classifier(Theme.query.all(), feedback=good + bad)
    assert learned.relevance("", "synthetic data and more synthetic data for tables", 5) > \
        learned.relevance("", "synthetic data and more synthetic data for robots", 5)


def test_mois_et_changement_d_annee():
    assert last_months(3, datetime(2027, 1, 15)) == [(2026, 11), (2026, 12), (2027, 1)]


def test_tendances(make_article):
    theme = Theme.query.first()
    today = datetime(2026, 12, 20)
    old = [make_article(f"copula sampling {i}", published_at=datetime(2026, 5, 2), theme_id=theme.id) for i in range(6)]
    new = [make_article(f"causal fidelity {i}", published_at=datetime(2026, 12, 2), theme_id=theme.id,
                        technologies=["SDV"]) for i in range(6)]
    data = monthly_by_theme(old + new, [theme], today=today)
    assert data["labels"][-1] == "déc. 2026"
    assert data["series"][0]["values"][-1] == 6 and sum(data["series"][0]["values"]) == 12
    assert [r["term"] for r in rising_terms(old + new, today=today)] == ["causal fidelity"]
    assert technology_table(old + new)[0]["name"] == "SDV"
