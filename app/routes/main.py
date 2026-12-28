from flask import Blueprint, render_template
from app.models import Article, Source, Theme

main = Blueprint("main", __name__)

@main.route("/")
def dashboard():
    validated_articles = Article.query.filter_by(status="validated").count()
    rejected_articles = Article.query.filter_by(status="rejected").count()
    total_articles = Article.query.count()
    total_sources = Source.query.filter_by(is_active=True).count()
    total_themes = Theme.query.count()

    classified_articles = Article.query.filter(
        Article.theme_id.isnot(None)
    ).count()

    unclassified_articles = total_articles - classified_articles

    # Nombre d'articles par thème
    themes_stats = []

    for theme in Theme.query.all():
        count = Article.query.filter_by(theme_id=theme.id).count()

        themes_stats.append({
            "name": theme.name,
            "count": count
        })

    # 5 derniers articles
    recent_articles = Article.query.order_by(
        Article.collected_at.desc()
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        total_articles=total_articles,
        total_sources=total_sources,
        total_themes=total_themes,
        classified_articles=classified_articles,
        unclassified_articles=unclassified_articles,
        themes_stats=themes_stats,
        recent_articles=recent_articles,
        validated_articles=validated_articles,
        rejected_articles=rejected_articles,
    )