from flask import Blueprint, flash, redirect, render_template, request, url_for

from app import db
from app.decorators import roles_required
from app.models import Keyword, Theme

themes = Blueprint("themes", __name__)


@themes.route("/")
@roles_required("specialiste_domaine")
def list_themes():
    return render_template("themes.html", themes=Theme.query.order_by(Theme.id).all())


@themes.route("/<int:theme_id>/keywords", methods=["POST"])
@roles_required("specialiste_domaine")
def add_keyword(theme_id):
    theme = db.get_or_404(Theme, theme_id)
    word = " ".join(request.form.get("word", "").lower().split())[:100]
    weight = min(3, max(1, request.form.get("weight", 2, type=int)))
    if len(word) < 2:
        flash("Saisissez un mot-clé d'au moins deux caractères.", "danger")
    elif Keyword.query.filter_by(word=word, theme_id=theme.id).first():
        flash("Ce mot-clé existe déjà dans ce thème.", "warning")
    else:
        db.session.add(Keyword(word=word, weight=weight, theme_id=theme.id))
        db.session.commit()
        flash(f"Mot-clé « {word} » ajouté. Relancez l'analyse pour l'appliquer.", "success")
    return redirect(url_for("themes.list_themes"))


@themes.route("/keywords/<int:keyword_id>/delete", methods=["POST"])
@roles_required("specialiste_domaine")
def delete_keyword(keyword_id):
    keyword = db.get_or_404(Keyword, keyword_id)
    db.session.delete(keyword)
    db.session.commit()
    flash(f"Mot-clé « {keyword.word} » supprimé. Relancez l'analyse pour l'appliquer.", "success")
    return redirect(url_for("themes.list_themes"))
