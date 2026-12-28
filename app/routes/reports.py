from datetime import date

from flask import Blueprint, Response, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.decorators import roles_required
from app.models import Article, Report, Theme, User
from app.services.taxonomy import SECTORS
from app.services.reporting import TEXTS, report_texts, create_report, default_period, render_pdf, send_newsletter

reports = Blueprint("reports", __name__)


@reports.route("/")
@login_required
def list_reports():
    start, end = default_period()
    return render_template(
        "reports.html", start=start, end=end,
        reports=Report.query.order_by(Report.id.desc()).all(),
        validated=Article.query.filter_by(status="validated").count(),
        subscribers=User.query.filter_by(newsletter=True, is_active=True).count(),
        themes=Theme.query.order_by(Theme.id).all(), sectors=SECTORS, texts=TEXTS)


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
    theme_id, sector = request.form.get("theme_id", type=int), request.form.get("sector")
    report = create_report(
        title, {name: request.form.get(name, "").strip()[:3000] or None for name in TEXTS}, start, end, current_user,
        theme=db.session.get(Theme, theme_id) if theme_id else None,
        sector=sector if sector in SECTORS else None)
    if not report:
        flash("Aucun article validé pour cette période et ce périmètre. Validez d'abord des articles.", "warning")
        return redirect(url_for("reports.list_reports"))
    flash("Bulletin créé.", "success")
    return redirect(url_for("reports.show", report_id=report.id))


@reports.route("/<int:report_id>")
@login_required
def show(report_id):
    report = db.get_or_404(Report, report_id)
    return render_template("report.html", report=report, texts=report_texts(report))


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
        counts = send_newsletter(report)
    except OSError:
        flash("Le serveur d'e-mail ne répond pas ou refuse la connexion. Vérifiez la configuration SMTP.", "danger")
    else:
        if current_app.config["SMTP_HOST"]:
            message = f"Bulletin envoyé par e-mail à {counts['smtp']} abonné(s)."
            if counts["outbox"]:
                message += f" {counts['outbox']} adresse(s) de démonstration ignorée(s)."
            if counts["refused"]:
                message += f" {counts['refused']} adresse(s) refusée(s)."
            flash(message, "success" if counts["smtp"] else "warning")
        else:
            flash(f"Bulletin envoyé à {counts['outbox']} abonné(s) dans data/outbox "
                  "(mode démonstration, sans serveur SMTP).", "success")
    return redirect(url_for("reports.show", report_id=report.id))
