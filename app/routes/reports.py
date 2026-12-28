from datetime import date

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.decorators import roles_required
from app.models import Article, Report, User
from app.services.reporting import create_report, default_period, render_pdf, send_newsletter

reports = Blueprint("reports", __name__)


@reports.route("/")
@login_required
def list_reports():
    start, end = default_period()
    return render_template(
        "reports.html", start=start, end=end,
        reports=Report.query.order_by(Report.id.desc()).all(),
        validated=Article.query.filter_by(status="validated").count(),
        subscribers=User.query.filter_by(newsletter=True).count())


@reports.route("/create", methods=["POST"])
@roles_required("specialiste_domaine")
def create():
    try:
        start = date.fromisoformat(request.form.get("start", ""))
        end = date.fromisoformat(request.form.get("end", ""))
    except ValueError:
        start = end = None
    if not start or start > end:
        flash("Choisissez une période valide.", "danger")
        return redirect(url_for("reports.list_reports"))
    title = request.form.get("title", "").strip()[:200] or f"Bulletin de veille du {end:%d/%m/%Y}"
    report = create_report(title, request.form.get("introduction", "").strip()[:3000], start, end, current_user)
    if not report:
        flash("Aucun article validé sur cette période. Validez d'abord des articles.", "warning")
        return redirect(url_for("reports.list_reports"))
    flash("Bulletin créé.", "success")
    return redirect(url_for("reports.show", report_id=report.id))


@reports.route("/<int:report_id>")
@login_required
def show(report_id):
    return render_template("report.html", report=db.get_or_404(Report, report_id))


@reports.route("/<int:report_id>.pdf")
@login_required
def pdf(report_id):
    report = db.get_or_404(Report, report_id)
    return Response(render_pdf(report), mimetype="application/pdf",
                    headers={"Content-Disposition": f"inline; filename=bulletin-{report.id}.pdf"})


@reports.route("/<int:report_id>/send", methods=["POST"])
@roles_required("specialiste_domaine", "professionnel_information")
def send(report_id):
    report = db.get_or_404(Report, report_id)
    try:
        sent, channel = send_newsletter(report)
    except OSError:
        flash("Le serveur d'e-mail ne répond pas. Vérifiez la configuration SMTP.", "danger")
    else:
        where = " dans data/outbox (mode démonstration, sans serveur SMTP)" if channel == "outbox" else ""
        flash(f"Bulletin envoyé à {sent} abonné(s){where}.", "success")
    return redirect(url_for("reports.show", report_id=report.id))
