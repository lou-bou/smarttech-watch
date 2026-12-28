"""Besoins de veille : le décideur pose une question, l'équipe y répond, il note sa décision."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.decorators import roles_required
from app.models import Need, Report, now

needs = Blueprint("needs", __name__)

TEAM = ("professionnel_information", "specialiste_domaine")


def count_waiting(user):
    """Besoins qui attendent une action de cet utilisateur."""
    if user.role in TEAM:
        return Need.query.filter(Need.status.in_(["new", "in_progress"])).count()
    if user.role == "decideur_strategique":
        return Need.query.filter_by(created_by_id=user.id, status="answered").count()
    return 0


def _text(name, limit=3000):
    return request.form.get(name, "").strip()[:limit]


def _back():
    return redirect(url_for("needs.list_needs"))


@needs.route("/")
@roles_required("decideur_strategique", *TEAM)
def list_needs():
    return render_template("needs.html", team=current_user.role in TEAM,
                           needs=Need.query.order_by(Need.id.desc()).all(),
                           reports=Report.query.order_by(Report.id.desc()).all())


@needs.route("/create", methods=["POST"])
@roles_required("decideur_strategique")
def create():
    question = _text("question", 300)
    if not question:
        flash("Écrivez la question à laquelle la veille doit répondre.", "danger")
        return _back()
    db.session.add(Need(question=question, scope=_text("scope") or None,
                        keywords=_text("keywords", 300) or None, created_by_id=current_user.id))
    db.session.commit()
    flash("Besoin transmis à l'équipe de veille.", "success")
    return _back()


@needs.route("/<int:need_id>/start", methods=["POST"])
@roles_required(*TEAM)
def start(need_id):
    need = db.get_or_404(Need, need_id)
    if need.status == "new":
        need.status, need.handled_by_id = "in_progress", current_user.id
        db.session.commit()
        flash("Besoin pris en charge.", "success")
    return _back()


@needs.route("/<int:need_id>/answer", methods=["POST"])
@roles_required(*TEAM)
def answer(need_id):
    need = db.get_or_404(Need, need_id)
    report_id, text = request.form.get("report_id", type=int), _text("answer")
    report = db.session.get(Report, report_id) if report_id else None
    if need.status == "decided":
        flash("La décision est déjà prise : ce besoin est clos.", "warning")
    elif not text and not report:
        flash("Écrivez une réponse ou choisissez un bulletin.", "danger")
    else:
        need.answer, need.report_id = text or None, report.id if report else None
        need.status, need.answered_at, need.handled_by_id = "answered", now(), current_user.id
        db.session.commit()
        flash("Réponse envoyée au décideur.", "success")
    return _back()


@needs.route("/<int:need_id>/decide", methods=["POST"])
@roles_required("decideur_strategique")
def decide(need_id):
    need = db.get_or_404(Need, need_id)
    if need.created_by_id != current_user.id:
        abort(404)
    decision = _text("decision")
    if need.status not in ("answered", "decided") or not decision:
        flash("Notez la décision après avoir reçu une réponse.", "danger")
    else:
        need.decision, need.decided_at, need.status = decision, now(), "decided"
        db.session.commit()
        flash("Décision enregistrée.", "success")
    return _back()
