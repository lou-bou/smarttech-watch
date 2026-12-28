
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from app.models import Source
from app.decorators import roles_required

sources = Blueprint("sources", __name__)


# Afficher toutes les sources
@sources.route("/")
@roles_required("professionnel_information")

def list_sources():
    all_sources = Source.query.order_by(Source.id.desc()).all()
    return render_template("sources.html", sources=all_sources)


# Ajouter une source
@sources.route("/add", methods=["POST"])
@roles_required("professionnel_information")

def add_source():
    name = request.form.get("name", "").strip()
    url = request.form.get("url", "").strip()
    source_type = request.form.get("source_type", "").strip()

    if not name or not url or source_type not in ["RSS", "Website"]:
        flash("Veuillez remplir correctement tous les champs.", "danger")
        return redirect(url_for("sources.list_sources"))

    if Source.query.filter_by(url=url).first():
        flash("Cette source existe déjà.", "warning")
        return redirect(url_for("sources.list_sources"))

    new_source = Source(
        name=name,
        url=url,
        source_type=source_type
    )

    db.session.add(new_source)
    db.session.commit()

    flash("Source ajoutée avec succès !", "success")
    return redirect(url_for("sources.list_sources"))


# Supprimer une source
@sources.route("/delete/<int:source_id>", methods=["POST"])
@roles_required("professionnel_information")

def delete_source(source_id):
    source = db.session.get(Source, source_id)

    if source is None:
        flash("Source introuvable.", "danger")
        return redirect(url_for("sources.list_sources"))

    if source.articles:
        flash("Impossible de supprimer cette source : elle possède des articles.", "warning")
        return redirect(url_for("sources.list_sources"))

    db.session.delete(source)
    db.session.commit()

    flash("Source supprimée avec succès.", "success")
    return redirect(url_for("sources.list_sources"))
