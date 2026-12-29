from flask import Blueprint, render_template
from flask_login import current_user, login_required
from sqlalchemy import func

from app import db
from app.models import Alert, AlertRule, Article, CollectionRun, Need, Report, Source, Theme, User
from app.services.analytics import count_field, monthly_by_theme, theme_totals
from app.services.jobs import is_running

main = Blueprint("main", __name__)


def _articles_context(only_validated):
    """Articles visibles et chiffres du graphique, communs aux tableaux de bord de l'équipe et du décideur."""
    relevant = Article.query.filter_by(is_relevant=True)
    visible = (relevant.filter_by(status="validated") if only_validated
               else relevant.filter(Article.status != "rejected"))
    articles, themes = visible.all(), Theme.query.order_by(Theme.id).all()
    return {
        "relevant": relevant.count(),
        "validated": relevant.filter_by(status="validated").count(),
        "monthly": monthly_by_theme(articles, themes),
        "by_theme": theme_totals(articles, themes),
        "technologies": count_field(articles, "technologies")[:6],
        "sectors": count_field(articles, "sectors")[:4],
        "recent": visible.order_by(Article.published_at.desc()).limit(6).all(),
    }


def _information():
    counts = dict(db.session.query(Article.source_id, func.count()).group_by(Article.source_id).all())
    active = Source.query.filter_by(is_active=True).all()
    return {
        **_articles_context(False),
        "needs": Need.query.filter(Need.status.in_(["new", "in_progress"])).order_by(Need.id.desc()).limit(4).all(),
        "runs": CollectionRun.query.order_by(CollectionRun.id.desc()).limit(5).all(),
        "sources": sorted(active, key=lambda s: (not s.last_error, -counts.get(s.id, 0)))[:7], "counts": counts,
    }


def _specialist():
    pending = Article.query.filter_by(is_relevant=True, status="pending")
    return {
        **_articles_context(False), "pending": pending.count(),
        "triage": pending.order_by(Article.relevance.desc(), Article.id.desc()).limit(6).all(),
    }


def _decider():
    return {
        **_articles_context(True),
        "needs": Need.query.filter_by(created_by_id=current_user.id).order_by(Need.id.desc()).limit(4).all(),
    }


def _admin():
    return {
        "users": User.query.order_by(User.username).all(),
        "subscribers": User.query.filter_by(newsletter=True, is_active=True).count(),
        "runs": CollectionRun.query.order_by(CollectionRun.id.desc()).limit(5).all(),
        "failing": Source.query.filter(Source.is_active, Source.last_error.isnot(None)).all(),
    }


# Chaque rôle a sa page d'accueil, centrée sur ce qu'il a à faire
HOMES = {"professionnel_information": ("home_information.html", _information),
         "specialiste_domaine": ("home_specialiste.html", _specialist),
         "decideur_strategique": ("home_decideur.html", _decider),
         "administrateur": ("home_admin.html", _admin)}


@main.route("/")
@login_required
def dashboard():
    template, context = HOMES[current_user.role]
    active = Source.query.filter_by(is_active=True)
    return render_template(
        template, **context(),
        total=Article.query.count(),
        active_sources=active.count(),
        source_errors=active.filter(Source.last_error.isnot(None)).count(),
        rules=AlertRule.query.filter_by(user_id=current_user.id).count(),
        alerts=Alert.query.filter_by(user_id=current_user.id, is_read=False)
                    .join(Article).order_by(Article.published_at.desc()).limit(6).all(),
        last_run=CollectionRun.query.order_by(CollectionRun.id.desc()).first(),
        last_report=Report.query.order_by(Report.id.desc()).first(),
        running=is_running(),
    )
