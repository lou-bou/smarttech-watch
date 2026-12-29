from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from sqlalchemy import func

from app import db
from app.decorators import roles_required
from app.models import CRITERIA, SOURCE_TYPES, Article, CollectionRun, Source
from app.services.collector import CollectError, check_public_url

sources = Blueprint("sources", __name__)


@sources.route("/")
@roles_required("professionnel_information")
def list_sources():
    counts = {sid: (total, int(relevant or 0)) for sid, total, relevant in
              db.session.query(Article.source_id, func.count(), func.sum(Article.is_relevant.cast(db.Integer)))
              .group_by(Article.source_id)}
    return render_template(
        "sources.html", types=SOURCE_TYPES, criteria=CRITERIA, counts=counts,
        sources=Source.query.order_by(Source.is_active.desc(), Source.name).all(),
        runs=CollectionRun.query.order_by(CollectionRun.id.desc()).limit(8).all())


@sources.route("/add", methods=["POST"])
@roles_required("professionnel_information")
def add_source():
    name = request.form.get("name", "").strip()[:150]
    url = request.form.get("url", "").strip()[:500]
    source_type = request.form.get("source_type", "")
    scores = {c: min(5, max(0, request.form.get(c, 3, type=int))) for c in CRITERIA}

    if not name or not url or source_type not in SOURCE_TYPES:
        flash("Veuillez remplir correctement tous les champs.", "danger")
    elif Source.query.filter_by(url=url).first():
        flash("Cette source existe déjà.", "warning")
    else:
        try:
            if source_type in ("RSS", "Website", "Sitemap"):
                check_public_url(url)
            db.session.add(Source(name=name, url=url, source_type=source_type, **scores,
                                  is_formal=request.form.get("is_formal") == "1",
                                  interval_hours=1 if source_type in ("RSS", "GitHub", "HackerNews") else 24))
            db.session.commit()
            flash("Source ajoutée. Elle sera lue à la prochaine collecte.", "success")
        except CollectError as e:
            flash(f"Source refusée : {e}.", "danger")
    return redirect(url_for("sources.list_sources"))


@sources.route("/toggle/<int:source_id>", methods=["POST"])
@roles_required("professionnel_information")
def toggle_source(source_id):
    source = db.get_or_404(Source, source_id)
    if source.source_type not in SOURCE_TYPES:
        abort(400)  # recherche en direct : la collecte ne sait pas lire cette source
    source.is_active = not source.is_active
    db.session.commit()
    flash(f"{source.name} : {'activée' if source.is_active else 'désactivée'}.", "success")
    return redirect(url_for("sources.list_sources"))


@sources.route("/delete/<int:source_id>", methods=["POST"])
@roles_required("professionnel_information")
def delete_source(source_id):
    source = db.get_or_404(Source, source_id)
    if source.articles:
        flash("Cette source possède des articles : désactivez-la au lieu de la supprimer.", "warning")
    else:
        db.session.delete(source)
        db.session.commit()
        flash("Source supprimée.", "success")
    return redirect(url_for("sources.list_sources"))
