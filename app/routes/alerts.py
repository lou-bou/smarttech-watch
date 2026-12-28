from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.models import Alert, AlertRule, Article
from app.services.alerting import matches

alerts = Blueprint("alerts", __name__)


def _own(model, item_id):
    item = db.get_or_404(model, item_id)
    if item.user_id != current_user.id:
        abort(404)
    return item


@alerts.route("/")
@login_required
def list_alerts():
    return render_template(
        "alerts.html",
        alerts=Alert.query.filter_by(user_id=current_user.id)
                    .join(Article).order_by(Alert.is_read, Article.published_at.desc()).limit(100).all(),
        rules=AlertRule.query.filter_by(user_id=current_user.id).order_by(AlertRule.id).all())


@alerts.route("/rules", methods=["POST"])
@login_required
def add_rule():
    label = request.form.get("label", "").strip()[:150]
    terms = ", ".join(t.strip() for t in request.form.get("terms", "").split(",") if t.strip())[:500]
    if not label or not terms:
        flash("Donnez un nom et au moins un terme à surveiller.", "danger")
        return redirect(url_for("alerts.list_alerts"))
    rule = AlertRule(user_id=current_user.id, label=label, terms=terms,
                     by_email=bool(request.form.get("by_email")))
    db.session.add(rule)
    db.session.commit()
    known = sum(matches(rule, a) for a in Article.query.filter_by(is_relevant=True))
    flash(f"Alerte créée. {known} article(s) déjà collectés correspondent ; "
          "vous serez prévenu pour les prochains.", "success")
    return redirect(url_for("alerts.list_alerts"))


@alerts.route("/rules/<int:rule_id>/delete", methods=["POST"])
@login_required
def delete_rule(rule_id):
    db.session.delete(_own(AlertRule, rule_id))
    db.session.commit()
    flash("Alerte supprimée.", "success")
    return redirect(url_for("alerts.list_alerts"))


@alerts.route("/read", methods=["POST"])
@login_required
def mark_read():
    Alert.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return redirect(url_for("alerts.list_alerts"))
