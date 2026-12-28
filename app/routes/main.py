from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.models import Alert, Article, CollectionRun, Report, Source, Theme
from app.services.analytics import monthly_by_theme
from app.services.jobs import is_running

main = Blueprint("main", __name__)


@main.route("/")
@login_required
def dashboard():
    decider = current_user.role == "decideur_strategique"
    relevant = Article.query.filter_by(is_relevant=True)
    visible = relevant.filter_by(status="validated") if decider else relevant.filter(Article.status != "rejected")
    articles = visible.all()
    themes = Theme.query.order_by(Theme.id).all()
    return render_template(
        "dashboard.html",
        decider=decider,
        total=Article.query.count(),
        relevant=relevant.count(),
        pending=relevant.filter_by(status="pending").count(),
        validated=relevant.filter_by(status="validated").count(),
        active_sources=Source.query.filter_by(is_active=True).count(),
        by_theme=[(t, sum(a.theme_id == t.id for a in articles)) for t in themes],
        monthly=monthly_by_theme(articles, themes),
        recent=visible.order_by(Article.published_at.desc()).limit(6).all(),
        alerts=Alert.query.filter_by(user_id=current_user.id, is_read=False)
                    .join(Article).order_by(Article.published_at.desc()).limit(5).all(),
        last_run=CollectionRun.query.order_by(CollectionRun.id.desc()).first(),
        last_report=Report.query.order_by(Report.id.desc()).first(),
        running=is_running(),
    )
