
from flask import Blueprint, render_template, redirect, url_for, flash
from datetime import datetime
import feedparser
from app import db
from app.models import Article, Source
from app.decorators import roles_required

articles = Blueprint("articles", __name__)


@articles.route("/")
@roles_required(
    "professionnel_information",
    "specialiste_domaine",
    "decideur_strategique"
)
def list_articles():
    all_articles = Article.query.order_by(
        Article.collected_at.desc()
    ).all()

    return render_template(
        "articles.html",
        articles=all_articles
    )

@articles.route("/collect", methods=["POST"])
@roles_required("professionnel_information")

def collect_articles():

    rss_sources = Source.query.filter_by(
        source_type="RSS",
        is_active=True
    ).all()

    new_articles = 0
    errors = 0

    print("\n========== DÉBUT DE LA COLLECTE ==========")

    for source in rss_sources:

        print("\nSOURCE :", source.name)

        try:
            # Utiliser l'API pour les sources arXiv
            if "arxiv.org/rss/" in source.url:
                entries = collect_arxiv_articles(source)

            else:
                feed = feedparser.parse(source.url)
                entries = feed.entries

                print("Articles récupérés :", len(entries))

            # Parcourir les articles
            for entry in entries:

                title = entry.get("title", "").strip()
                article_url = entry.get("link", "").strip()
                description = entry.get("summary", "")

                if not title or not article_url:
                    continue

                # Vérifier les doublons
                existing = Article.query.filter_by(
                    url=article_url
                ).first()

                if existing:
                    continue

                # Date de publication
                published_at = None

                if entry.get("published_parsed"):
                    published_at = datetime(
                        *entry.published_parsed[:6]
                    )

                article = Article(
                    title=title,
                    description=description,
                    url=article_url,
                    published_at=published_at,
                    source_id=source.id
                )

                db.session.add(article)
                new_articles += 1

            source.last_checked = datetime.utcnow()

        except Exception as e:
            print("ERREUR :", str(e))
            errors += 1

    try:
        db.session.commit()

        print("\n========== RÉSULTAT ==========")
        print("NOUVEAUX ARTICLES :", new_articles)
        print("ERREURS :", errors)

        flash(
            f"Collecte terminée : {new_articles} nouveaux articles ajoutés. "
            f"Erreurs : {errors}.",
            "success"
        )

    except Exception as e:
        db.session.rollback()
        print("ERREUR SAUVEGARDE :", str(e))

        flash("Erreur lors de l'enregistrement.", "danger")

    return redirect(url_for("articles.list_articles"))
from app.models import Theme, Keyword

@articles.route("/classify", methods=["POST"])
@roles_required("specialiste_domaine")
def classify_articles():

    themes_data = {
        "Données synthétiques": [
            "synthetic data",
            "synthetic dataset",
            "synthetic datasets",
            "artificial data",
            "generated data",
            "data generation",
            "synthetic information",
            "tabular data",
            "gretel",
            "mostly ai",
            "ydata",
            "synthetic population",
            "synthetic records"
        ],

        "Data Augmentation": [
            "data augmentation",
            "image augmentation",
            "text augmentation",
            "data enrichment",
            "diffusion model",
            "diffusion models",
            "generative model",
            "generative models",
            "gan",
            "generative adversarial",
            "machine learning",
            "deep learning",
            "neural network",
            "training dataset"
        ],

        "Confidentialité et qualité": [
            "data privacy",
            "privacy protection",
            "personal data",
            "data protection",
            "anonymization",
            "anonymisation",
            "re-identification",
            "data security",
            "data quality",
            "privacy risk",
            "data breach",
            "data breaches"
        ]
    }

    # 1. Créer les thèmes et les mots-clés
    for theme_name, words in themes_data.items():

        theme = Theme.query.filter_by(name=theme_name).first()

        if not theme:
            theme = Theme(name=theme_name)
            db.session.add(theme)
            db.session.flush()

        for word in words:

            existing = Keyword.query.filter_by(
                word=word,
                theme_id=theme.id
            ).first()

            if not existing:
                keyword = Keyword(
                    word=word,
                    theme_id=theme.id
                )
                db.session.add(keyword)

    db.session.flush()

    # 2. Classifier les articles
    all_articles = Article.query.all()
    classified = 0
    unclassified = 0

    themes = Theme.query.all()

    for article in all_articles:

        text = (
            (article.title or "") + " " +
            (article.description or "") + " " +
            (article.content or "")
        ).lower()

        article.theme_id = None

        for theme in themes:

            for keyword in theme.keywords:

                if keyword.word.lower() in text:
                    article.theme_id = theme.id
                    classified += 1
                    break

            if article.theme_id:
                break

        if not article.theme_id:
            unclassified += 1

    # 3. Enregistrer les résultats
    db.session.commit()

    flash(
        f"Classification terminée : {classified} article(s) classifié(s), "
        f"{unclassified} non classifié(s).",
        "success"
    )

    return redirect(url_for("articles.list_articles"))



def collect_arxiv_articles(source):
    import requests
    import feedparser

    # Récupérer la catégorie depuis l'URL RSS
    category = source.url.rstrip("/").split("/")[-1]

    # Interroger l'API officielle arXiv
    params = {
        "search_query": f"cat:{category}",
        "start": 0,
        "max_results": 100,
        "sortBy": "submittedDate",
        "sortOrder": "descending"
    }

    response = requests.get(
        "https://export.arxiv.org/api/query",
        params=params,
        headers={"User-Agent": "SmartTechWatch/1.0"},
        timeout=30
    )

    response.raise_for_status()

    feed = feedparser.parse(response.content)

    print("API arXiv :", category)
    print("Articles récupérés :", len(feed.entries))

    return feed.entries


@articles.route("/validate/<int:article_id>", methods=["POST"])
@roles_required("specialiste_domaine")
def validate_article(article_id):
    from flask import redirect, url_for, flash
    from app import db
    from app.models import Article

    article = Article.query.get_or_404(article_id)
    article.status = "validated"

    db.session.commit()
    flash("Article validé avec succès !", "success")

    return redirect(url_for("articles.list_articles"))


@articles.route("/reject/<int:article_id>", methods=["POST"])
@roles_required("specialiste_domaine")
def reject_article(article_id):
    from flask import redirect, url_for, flash
    from app import db
    from app.models import Article

    article = Article.query.get_or_404(article_id)
    article.status = "rejected"

    db.session.commit()
    flash("Article rejeté.", "warning")

    return redirect(url_for("articles.list_articles"))