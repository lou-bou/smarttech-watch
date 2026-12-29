import csv
import io
from datetime import datetime, timedelta

from flask import (Blueprint, Response, abort, current_app, flash, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required

from app import db
from app.decorators import roles_required
from app.models import STATUS_LABELS, Article, CollectionRun, Source, Theme, now
from app.routes.auth import safe_next
from app.services import jobs, live
from app.services.pipeline import classify_all

articles = Blueprint("articles", __name__)


def _date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def _filtered_query():
    """Applique les filtres de l'URL. Le décideur ne voit que les articles validés."""
    args = request.args
    query = Article.query
    if current_user.role == "decideur_strategique":
        query = query.filter_by(status="validated")
    else:
        if args.get("scope") == "off":
            query = query.filter_by(is_relevant=False)
        elif args.get("scope") != "all":
            query = query.filter_by(is_relevant=True)
        if args.get("status") in STATUS_LABELS:
            query = query.filter_by(status=args["status"])
    words = args.get("q", "").split()[:8]
    for word in words:  # tous les mots doivent être présents
        query = query.filter(
            Article.title.icontains(word, autoescape=True)
            | Article.description.icontains(word, autoescape=True)
            | Article.content.icontains(word, autoescape=True)
            | Article.analyst_note.icontains(word, autoescape=True))
    if args.get("theme", type=int):
        query = query.filter_by(theme_id=args.get("theme", type=int))
    if args.get("source", type=int):
        query = query.filter_by(source_id=args.get("source", type=int))
    if _date(args.get("from")):
        query = query.filter(Article.published_at >= _date(args["from"]))
    if _date(args.get("to")):
        query = query.filter(Article.published_at < _date(args["to"]) + timedelta(days=1))
    if args.get("sort") == "relevance":
        return query.order_by(Article.relevance.desc(), Article.id.desc())
    if words and args.get("sort") != "recent":  # d'abord les titres qui contiennent les mots cherchés
        in_title = sum(db.case((Article.title.icontains(w, autoescape=True), 1), else_=0) for w in words)
        query = query.order_by(in_title.desc())
    return query.order_by(Article.published_at.is_(None), Article.published_at.desc(), Article.id.desc())


@articles.route("/")
@login_required
def list_articles():
    filters = {k: v for k, v in request.args.items() if k not in ("page", "sel") and v}
    page = _filtered_query().paginate(per_page=20, error_out=False)
    wanted = request.args.get("sel", type=int)  # article affiché à droite de la liste
    return render_template(
        "articles.html", page=page,
        selected=next((a for a in page.items if a.id == wanted), page.items[0] if page.items else None),
        themes=Theme.query.order_by(Theme.id).all(),
        sources=Source.query.order_by(Source.name).all(),
        statuses=STATUS_LABELS, filters=filters,
        running=jobs.is_running(),
        last_run=CollectionRun.query.order_by(CollectionRun.id.desc()).first(),
    )


@articles.route("/export.csv")
@login_required
def export_csv():
    def safe(value):  # empêche un tableur d'exécuter un titre commençant par "="
        value = str(value or "")
        return "'" + value if value[:1] in "=+-@\t\r" else value

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Titre", "Thème", "Source", "Date", "Pertinence", "Statut", "Résumé", "Avis", "URL"])
    for a in _filtered_query():
        writer.writerow(map(safe, [
            a.title, a.theme.name if a.theme else "", a.source.name,
            a.published_at.strftime("%d/%m/%Y") if a.published_at else "",
            f"{a.relevance:.2f}", a.status_label, a.summary, a.analyst_note, a.url]))
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=veille.csv"})


@articles.route("/<int:article_id>")
@login_required
def show(article_id):
    article = db.get_or_404(Article, article_id)
    if current_user.role == "decideur_strategique" and article.status != "validated":
        abort(404)
    template = "_detail.html" if "panel" in request.args else "article.html"
    return render_template(template, article=article,
                           themes=Theme.query.order_by(Theme.id).all())


@articles.route("/collect", methods=["POST"])
@roles_required("professionnel_information")
def collect():
    if jobs.start_collection(current_app._get_current_object()):
        flash("Collecte lancée. Elle dure environ une minute.", "info")
    else:
        flash("Une collecte est déjà en cours.", "warning")
    return redirect(url_for("articles.list_articles"))


@articles.route("/classify", methods=["POST"])
@roles_required("specialiste_domaine")
def classify():
    result = classify_all()
    flash(f"{result['total']} articles analysés : {result['relevant']} dans le sujet, "
          f"{result['filtered']} filtrés."
          + (" Le modèle a tenu compte de vos validations." if result["learned"] else ""), "success")
    return redirect(url_for("articles.list_articles"))


@articles.route("/<int:article_id>/review", methods=["POST"])
@roles_required("specialiste_domaine")
def review(article_id):
    article = db.get_or_404(Article, article_id)
    decision = request.form.get("decision")
    if decision not in STATUS_LABELS:
        abort(400)
    previous, article.status = article.status, decision
    article.reviewed_at = now() if decision != "pending" else None
    article.reviewed_by_id = current_user.id if decision != "pending" else None
    if "note" in request.form:
        article.analyst_note = request.form["note"].strip()[:2000] or None
    theme_id = request.form.get("theme_id", type=int)
    if theme_id and theme_id != article.theme_id and db.session.get(Theme, theme_id):
        article.theme_id, article.theme_locked = theme_id, True
    if decision == "validated":
        article.is_relevant = True
    db.session.commit()
    flash({"text": f"« {article.title[:80]} » : {article.status_label.lower()}.",
           "undo": article.id if previous != decision else None, "previous": previous}, "success")
    return redirect(safe_next(request.form.get("back")) or url_for("articles.show", article_id=article.id))


@articles.route("/live")
@roles_required("professionnel_information", "specialiste_domaine")
def live_search():
    q = request.args.get("q", "").strip()[:200]
    results, bases = live.search(q)
    return render_template("live.html", q=q, results=results, bases=bases)


@articles.route("/live/add", methods=["POST"])
@roles_required("professionnel_information", "specialiste_domaine")
def live_add():
    article = live.add(request.form.get("item", ""))
    if not article:
        abort(400)
    text = "Article ajouté à la veille." if article.is_relevant else (
        "Article ajouté, mais le filtre le juge hors sujet : validez-le pour le garder dans la veille.")
    if request.headers.get("X-Requested-With") == "fetch":  # ajout sans recharger la page
        return {"url": url_for("articles.show", article_id=article.id), "text": text}
    flash(text, "success" if article.is_relevant else "warning")
    return redirect(url_for("articles.show", article_id=article.id))
